"""Appens tjenester (panelet, automationer og stemmen kalder dem). Erstatter scripts madplan_byt_dage, _foreslaa_ret, _gem_ret, _en_ret,
madplan_behandl_svar/_send_svar og automation.trigger på ugeplanen, plus lager, vægt og import fra de gamle lister."""
from __future__ import annotations

import re
from datetime import date

import voluptuous as vol

from homeassistant.core import HomeAssistant, ServiceCall, SupportsResponse
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.service import async_register_admin_service
from homeassistant.util import dt as dt_util


from . import ai_struktur, basis, byt, lager, plan, vare
from .const import BUTIKKER, DOMAIN
from .koordinator import Madplan

DAG = vol.In(["Mandag", "Tirsdag", "Onsdag", "Torsdag", "Fredag", "Lørdag", "Søndag"])
GAMLE = {"retter": "todo.madplan", "lager": "todo.kodlager", "indkob": "todo.indkobsliste_2"}


def _mp(hass: HomeAssistant, skriver: bool = False) -> Madplan:
    """skriver: kun importen afvises, mens planen laves (den erstatter hele lister). Alt andet må ændres imens – planen skriver
    ind i listerne, som de er, når AI'en har svaret."""
    e = hass.config_entries.async_loaded_entries(DOMAIN)
    if not e:
        raise ServiceValidationError("Madplanen er ikke sat op")
    if skriver and e[0].runtime_data._laas.locked():  # noqa: SLF001
        raise ServiceValidationError("Madplanen laves lige nu – prøv igen om et minut")
    return e[0].runtime_data


def _ikke_basis(mp: Madplan, varer: list) -> list[str]:
    """Varer til indkøbslisten minus aktive basisvarer (præcist navn eller kontrolleret synonym) – ens for alle opskriftsflows."""
    daekket = basis.daekker(mp.basis_aktive())
    return [str(v) for v in varer if vare.dele(str(v))[0] not in daekket]


def registrer(hass: HomeAssistant) -> None:
    async def lav_plan(c: ServiceCall):
        return {"resultat": await _mp(hass).lav_plan("manuel")}

    async def behandl_svar(c: ServiceCall):
        return {"status": await _mp(hass).behandl_svar(c.data.get("svar"), c.data["alt"], c.data.get("ikke"), c.data.get("hjemme"), c.data.get("udloeb"))}

    async def drop_ret(c: ServiceCall):
        return await _mp(hass).drop_ret(c.data["dag"], c.data["uid"], c.data.get("fjern") or [], c.data.get("udloeb"), c.data.get("rest", ""),
                                        c.data.get("portioner"))

    async def byt_dage(c: ServiceCall):
        """Retterne flyttes på stedet (de beholder deres id), og pakker på lageret følger med til den nye dag.
        Tjek og ændring sker uden await imellem, så to telefoner aldrig skriver ind i en halv ændring."""
        mp = _mp(hass)
        R, L = mp.lister["retter"], mp.lister["lager"]
        r = byt.byt_dage(R.alle("needs_action"), c.data["dag_a"], c.data["dag_b"])
        if r is None:
            raise ServiceValidationError("Begge dage skal have en ret, der ikke er spist")
        a, b = (next(x for x in R.alle() if x["uid"] == u) for u in r["fjern"])
        (navn_a, due_a, _), (navn_b, due_b, _) = r["tilfoej"]  # a's ret på b's dag, b's ret på a's dag
        aendr = (lager.flyt(L.alle("needs_action"), a, a["summary"].split(" - ", 1)[1], due_a or "")
                 + lager.flyt(L.alle("needs_action"), b, b["summary"].split(" - ", 1)[1], due_b or ""))
        R.saet(a["uid"], summary=navn_a, due=due_a)
        R.saet(b["uid"], summary=navn_b, due=due_b)
        for uid, besk in aendr:
            L.saet(uid, description=besk)
        await R.gem()
        if aendr:
            await L.gem()

    async def foreslaa_ret(c: ServiceCall):
        mp = _mp(hass)
        L = mp.lister["lager"].alle("needs_action")
        k = byt.kontekst(mp.lister["retter"].alle(), mp.lister["indkob"].alle(), [p for p in L if lager.sted(p) == "fryser"],
                         mp.t["historik"], c.data["dag"], dt_util.now(), mp.tider())
        if k is None:
            raise ServiceValidationError("Dagen har ingen ret, der kan byttes")
        hjemme = [p["summary"] for p in L if lager.sted(p) != "fryser"] + [f"{', '.join(d['koebt'])[:300]} (fra {d['navn']})"
                                                                           for d in mp.t["droppet"] if d.get("koebt")]  # droppede retters købte varer
        if hjemme:
            k["hjemme"] = "; ".join(x for x in (k["hjemme"], "; ".join(hjemme)) if x)
        dag = date.fromisoformat(k["gammel"]["due"][:10]) if k["gammel"].get("due") else None
        if not mp.personer(dag):  # ingen spiser med den dag (fast fravær) – så til hele familien
            dag = None
        data = await mp.ai("Byt en ret i madplanen", byt.foreslaa_prompt(k, c.data["dag"], c.data.get("oenske"), mp.personer(dag), mp.portioner(dag),
                                                                         mp.basis_aktive(), mp.ekstra(), c.data.get("aendring")),
                           ai_struktur.BYT_RET)
        res = byt.foreslaa_resultat(data, k["gammel"]["uid"]) if data else None
        if res is None:
            raise ServiceValidationError(f"AI'en svarede ikke med en hel opskrift ({mp.ai_fejl or 'svaret manglede noget'}) – prøv igen")
        return res | {"mangler": _ikke_basis(mp, res["mangler"])}

    async def gem_ret(c: ServiceCall):
        """Byt ret, gæster og fortryd. Retten får et nyt id, så en anden telefon, der gemmer oven i, afvises ("ændret i mellemtiden").
        Lagerets pakker følger med, hvis den nye ret bruger dem, ellers frigives de. Basisvarer kommer ikke på indkøbslisten."""
        mp = _mp(hass)
        R, I, L = mp.lister["retter"], mp.lister["indkob"], mp.lister["lager"]
        g = byt.gem_ret_tjek(R.alle("needs_action"), I.alle("needs_action"), c.data["dag"], c.data["uid"], c.data["beskrivelse"], c.data.get("fjern"))
        if g is None:
            raise ServiceValidationError("Retten er ændret i mellemtiden, eller opskriften er ikke hel")
        gammel, fjernes = g
        ny = R.ny(f"{c.data['dag']} - {c.data['navn']}", c.data["beskrivelse"], gammel.get("due"))
        aendr = lager.ny_ret(L.alle("needs_action"), gammel, gammel["summary"].split(" - ", 1)[1], ny, c.data["navn"], gammel.get("due") or "",
                             re.split(r",(?!\d)", plan.ingredienser(c.data["beskrivelse"]))) if gammel.get("due") else []
        R.slet([gammel["uid"]])
        # gæsternes grundlag: samme ret (med/uden gæster) beholder sit; en ny ret er skrevet til dagens familie
        samme = c.data["navn"].split(" (med gæster")[0] == gammel["summary"].split(" - ", 1)[-1].split(" (med gæster")[0]
        port = mp.t["ret_port"].pop(gammel["uid"], None)
        if samme and port is not None:
            mp.t["ret_port"][ny] = port
        elif gammel.get("due"):
            mp.t["ret_port"][ny] = mp.portioner(date.fromisoformat(gammel["due"][:10]))
        ny_i, gl_i = (vare.norm(plan.ingredienser(x)) for x in (c.data["beskrivelse"], gammel.get("description") or ""))
        for d in mp.t["droppet"]:
            d["koebt"] = [l for l in d.get("koebt") or [] if not ((n := vare.dele(l)[0]) and vare.hel(n, ny_i) and not vare.hel(n, gl_i))]
        for v in _ikke_basis(mp, c.data.get("tilfoej") or []):
            I.ny(v, plan.AI_VARE)
        I.slet(fjernes)
        for uid, besk in aendr:
            L.saet(uid, description=besk)
        await R.gem()
        await I.gem()
        if aendr:
            await L.gem()
        await mp._gem()  # noqa: SLF001 – droppede varer og retternes grundlag

    async def en_ret(c: ServiceCall):
        mp = _mp(hass)
        dag = mp.i_dag() if mp.personer(mp.i_dag()) else None  # dem, der spiser med i dag
        data = await mp.ai("En ret ud fra køleskabet", byt.en_ret_prompt(c.data["har"], c.data.get("oenske"), mp.personer(dag), mp.portioner(dag),
                                                                         mp.basis_aktive(), mp.ekstra(feedback=False),
                                                                         mp.tider()[dt_util.now().weekday() >= 5]),
                           ai_struktur.EN_RET)
        if data is None:
            raise ServiceValidationError(f"AI'en svarede ikke ({mp.ai_fejl}) – prøv igen")
        res = byt.en_ret_resultat(data)
        return res | {"mangler": _ikke_basis(mp, res["mangler"])}

    async def hent_tilbud(c: ServiceCall):
        """Ugens tilbud i ugens butik (eller den angivne) – til priserne på indkøbslisten. kilde None = ingen nøgle til kæden."""
        mp = _mp(hass)
        navn = c.data.get("butik") or mp.t["butik"]
        bid = next((k for k, v in BUTIKKER.items() if navn and v.lower() in navn.lower()), None)
        if bid is None:
            return {"butik": navn, "tilbud": [], "kilde": None}
        t, kilde = await mp.tilbud_raa(bid)
        return {"butik": BUTIKKER[bid], "tilbud": t, "kilde": kilde}

    async def gem_rester(c: ServiceCall):
        mp = _mp(hass)
        mp.t["rester"] = c.data["tekst"].strip()[:255]
        await mp._gem()  # noqa: SLF001

    async def lager_tilfoej(c: ServiceCall):
        """antal: flere ens pakker (fryseren) – hver bliver sin egen pakke med eget id, så de kan reserveres og tages op hver for sig."""
        navn = f"{c.data['navn'].strip()} {c.data.get('maengde', '').strip()}".strip()
        L = _mp(hass).lister["lager"]
        for _ in range(c.data["antal"]):
            L.ny(navn, lager.foerste_linje(c.data["sted"], c.data.get("optoening"), c.data.get("udloeb")))
        await L.gem()

    async def lager_ret(c: ServiceCall):
        """Ret eller flyt én pakke. Reservationen (Bruges …/Ret-id) bevares; stedets linje skrives kun om, når sted/optøning/udløb ændres."""
        L = _mp(hass).lister["lager"]
        p = next((x for x in L.alle() if x["uid"] == c.data["uid"]), None)
        if p is None:
            raise ServiceValidationError("Varen findes ikke på lageret")
        linjer = (p.get("description") or "").split("\n")
        sted = c.data.get("sted", lager.sted(p))
        if sted != lager.sted(p) or "optoening" in c.data or "udloeb" in c.data:
            linjer[0] = lager.foerste_linje(sted, c.data.get("optoening"), c.data.get("udloeb"))
        navn = (c.data.get("navn") or "").strip()
        L.saet(p["uid"], summary=f"{navn} {c.data.get('maengde', '').strip()}".strip() if navn else None, description="\n".join(linjer))
        await L.gem()

    async def lager_taget_op(c: ServiceCall):
        L = _mp(hass).lister["lager"]
        p = next((x for x in L.alle() if x["uid"] == c.data["uid"]), None)
        if p is None:
            raise ServiceValidationError("Varen findes ikke på lageret")
        await L.ret(p["uid"], description=lager.taget_op(p, dt_util.now().date()))

    async def afmeld(c: ServiceCall):
        try:
            await _mp(hass).afmeld(c.data["person"], c.data["dato"], c.data["spiser_med"])
        except HomeAssistantError as e:
            raise ServiceValidationError(str(e)) from e

    async def registrer_vaegt(c: ServiceCall):
        await _mp(hass).registrer_vaegt(c.data["person"], c.data["kg"])

    async def tabs_koebt(c: ServiceCall):
        mp = _mp(hass)
        if not mp.opvasker:
            raise ServiceValidationError("Vælg en opvasker under PHome Madplans indstillinger først")
        await mp.tabs_koebt(c.data["antal"])

    async def tabs_saet(c: ServiceCall):
        mp = _mp(hass)
        if not mp.opvasker:
            raise ServiceValidationError("Vælg en opvasker under PHome Madplans indstillinger først")
        await mp.tabs_saet(c.data["antal"])

    async def basisvare(c: ServiceCall):
        try:
            await _mp(hass).basisvare(c.data["handling"], c.data.get("id"), c.data.get("navn"), c.data.get("uid"), c.data.get("status", "hjemme"),
                                      c.data.get("liste", "basis"), c.data.get("uger"))
        except HomeAssistantError as e:
            raise ServiceValidationError(str(e)) from e

    async def planvalg(c: ServiceCall):
        try:
            await _mp(hass).planvalg(c.data.get("laas"), c.data.get("spar"), c.data.get("dag"), c.data.get("grund"))
        except HomeAssistantError as e:
            raise ServiceValidationError(str(e)) from e

    async def feedback(c: ServiceCall):
        try:
            return {"slaaet_til": await _mp(hass).feedback(c.data["uid"], c.data["type"])}
        except HomeAssistantError as e:
            raise ServiceValidationError(str(e)) from e

    async def butikker(c: ServiceCall):
        return await _mp(hass).butikker_naer()

    async def importer(c: ServiceCall):
        """Engangsflytning fra de gamle lister og hjælpere. Læser kun – de gamle lister og hjælpere røres ikke."""
        mp = _mp(hass, True)
        if any(l.punkter for l in mp.lister.values()) and not c.data["overskriv"]:
            raise ServiceValidationError("Appens lister er ikke tomme. Brug overskriv, hvis de skal erstattes.")
        antal = {}
        for noegle, gammel in GAMLE.items():
            if hass.states.get(gammel) is None:
                continue
            r = await hass.services.async_call("todo", "get_items", {"entity_id": gammel, "status": ["needs_action", "completed"]},
                                               blocking=True, return_response=True)
            l = mp.lister[noegle]
            l.punkter = [{k: (v[:10] if k == "due" else v) for k, v in p.items() if k in ("uid", "summary", "status", "description", "due", "completed")}
                         for p in r[gammel]["items"]]
            await l._gem()  # noqa: SLF001
            antal[noegle] = len(l.punkter)
        st = lambda e: (s.state if (s := hass.states.get(e)) and s.state not in ("unknown", "unavailable") else None)  # noqa: E731
        for felt, e in (("rester", "input_text.madplan_rester"), ("udloeb", "input_text.madplan_udloeb"), ("rester_gaet", "input_text.madplan_rester_gaet"),
                        ("butik", "input_text.madplan_butik"), ("svar_status", "input_text.madplan_svar_status")):
            if (v := st(e)) is not None:
                mp.t[felt] = v
        if (v := st("counter.opvasketabs")) is not None:  # den gamle tæller
            mp.t["tabs"] = int(float(v))
        for felt, e in (("svar_givet", "input_boolean.madplan_svar_givet"), ("afventer", "input_boolean.madplan_afventer_kvittering")):
            if (v := st(e)) is not None:
                mp.t[felt] = v == "on"
        if (h := hass.states.get("sensor.madplan_historik")) and isinstance(h.attributes.get("uger"), list):
            mp.t["historik"] = h.attributes["uger"][:4]
        if pid := c.data.get("vaegt_person"):
            if not any(p["id"] == pid and p["kur"] for p in mp.personer()):
                raise ServiceValidationError("vaegt_person skal være en person på kur (personens id fra opsætningen)")
            v = {}
            for felt, e in (("seneste", "input_number.vaegt_seneste"), ("seneste_dato", "input_datetime.vaegt_seneste_dato"),
                            ("forrige", "input_number.vaegt_forrige"), ("forrige_dato", "input_datetime.vaegt_forrige_dato")):
                if (x := st(e)) is not None:
                    v[felt] = float(x) if "dato" not in felt else x[:10]
            mp.t["vaegt"][pid] = v
        await mp._gem()  # noqa: SLF001
        return {"importeret": antal}

    async_register_admin_service(hass, DOMAIN, "importer", importer, vol.Schema(
        {vol.Optional("overskriv", default=False): cv.boolean, vol.Optional("vaegt_person"): cv.string}), SupportsResponse.OPTIONAL)
    S = SupportsResponse
    for navn, f, schema, svar_ in (
        ("lav_plan", lav_plan, {}, S.OPTIONAL),
        ("behandl_svar", behandl_svar, {vol.Optional("svar"): cv.string, vol.Optional("alt", default=False): cv.boolean,
                                        vol.Optional("ikke"): [vol.In(["mandag", "tirsdag", "onsdag", "torsdag", "fredag", "lørdag", "søndag"])],
                                        vol.Optional("hjemme"): vol.All(cv.ensure_list, [cv.string], vol.Length(max=40)),
                                        vol.Optional("udloeb"): {cv.string: cv.date}}, S.OPTIONAL),
        ("drop_ret", drop_ret, {vol.Required("dag"): DAG, vol.Required("uid"): cv.string, vol.Optional("fjern"): [cv.string],
                                vol.Optional("udloeb"): cv.date, vol.Optional("rest"): vol.All(cv.string, vol.Length(max=60)),
                                vol.Optional("portioner"): vol.All(vol.Coerce(int), vol.Range(min=1, max=30))}, S.OPTIONAL),
        ("byt_dage", byt_dage, {vol.Required("dag_a"): DAG, vol.Required("dag_b"): DAG}, S.NONE),
        ("foreslaa_ret", foreslaa_ret, {vol.Required("dag"): DAG, vol.Optional("oenske"): cv.string, vol.Optional("aendring"): cv.string}, S.ONLY),
        ("gem_ret", gem_ret, {vol.Required("dag"): DAG, vol.Required("uid"): cv.string, vol.Required("navn"): cv.string,
                              vol.Required("beskrivelse"): cv.string, vol.Optional("tilfoej"): [cv.string], vol.Optional("fjern"): [cv.string]}, S.NONE),
        ("en_ret", en_ret, {vol.Required("har"): cv.string, vol.Optional("oenske"): cv.string}, S.ONLY),
        ("butikker", butikker, {}, S.ONLY),
        ("planvalg", planvalg, {vol.Optional("laas"): vol.All(cv.ensure_list, [cv.string], vol.Length(max=3)), vol.Optional("spar"): cv.boolean,
                                vol.Inclusive("dag", "dag"): cv.date, vol.Inclusive("grund", "dag"): vol.In(["", "ingen", "ude", "selv", "rester"])}, S.NONE),
        ("feedback", feedback, {vol.Required("uid"): cv.string, vol.Required("type"): vol.In(["igen", "favorit", "kedelig", "lang", "boern"])}, S.OPTIONAL),
        ("basisvare", basisvare, {vol.Required("handling"): vol.In(["tilfoej", "omdoeb", "fjern", "tom", "fyldt", "fra_lager", "rytme"]),
                                  vol.Optional("liste", default="basis"): vol.In(["basis", "faste"]),
                                  vol.Optional("uger"): vol.All(vol.Coerce(int), vol.Range(0, 8)),
                                  vol.Optional("id"): cv.string, vol.Optional("navn"): cv.string, vol.Optional("uid"): cv.string,
                                  vol.Optional("status", default="hjemme"): vol.In(["hjemme", "mangler"])}, S.NONE),
        ("hent_tilbud", hent_tilbud, {vol.Optional("butik"): cv.string}, S.ONLY),
        ("gem_rester", gem_rester, {vol.Required("tekst"): cv.string}, S.NONE),
        ("lager_tilfoej", lager_tilfoej, {vol.Required("navn"): cv.string, vol.Required("sted"): vol.In(lager.STEDER),
                                          vol.Optional("maengde"): cv.string, vol.Optional("optoening"): vol.In(["1", "2", "frost"]),
                                          vol.Optional("udloeb"): cv.date, vol.Optional("antal", default=1): vol.All(vol.Coerce(int), vol.Range(1, 20))},
         S.NONE),
        ("lager_taget_op", lager_taget_op, {vol.Required("uid"): cv.string}, S.NONE),
        ("lager_ret", lager_ret, {vol.Required("uid"): cv.string, vol.Optional("navn"): cv.string, vol.Optional("maengde"): cv.string,
                                  vol.Optional("sted"): vol.In(lager.STEDER), vol.Optional("optoening"): vol.In(["1", "2", "frost"]),
                                  vol.Optional("udloeb"): cv.date}, S.NONE),
        ("tabs_koebt", tabs_koebt, {vol.Required("antal"): vol.All(vol.Coerce(int), vol.Range(1, 1000))}, S.NONE),
        ("tabs_saet", tabs_saet, {vol.Required("antal"): vol.All(vol.Coerce(int), vol.Range(0, 1000))}, S.NONE),
        ("afmeld", afmeld, {vol.Required("person"): cv.string, vol.Required("dato"): cv.date, vol.Optional("spiser_med", default=False): cv.boolean}, S.NONE),
        ("registrer_vaegt", registrer_vaegt, {vol.Required("person"): cv.string, vol.Required("kg"): vol.All(vol.Coerce(float), vol.Range(30, 300))}, S.NONE),
    ):
        hass.services.async_register(DOMAIN, navn, f, vol.Schema(schema), supports_response=svar_)
