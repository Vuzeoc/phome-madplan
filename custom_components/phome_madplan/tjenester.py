"""Appens tjenester (panelet, automationer og stemmen kalder dem). Erstatter scripts madplan_byt_dage, _foreslaa_ret, _gem_ret, _en_ret,
madplan_behandl_svar/_send_svar og automation.trigger på ugeplanen, plus lager, vægt og import fra de gamle lister."""
from __future__ import annotations

import voluptuous as vol

from homeassistant.core import HomeAssistant, ServiceCall, SupportsResponse
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.service import async_register_admin_service
from homeassistant.util import dt as dt_util

from homeassistant.helpers.aiohttp_client import async_get_clientsession

from . import ai_struktur, byt, lager, plan, tilbud
from .const import BUTIKKER, DOMAIN
from .koordinator import Madplan

DAG = vol.In(["Mandag", "Tirsdag", "Onsdag", "Torsdag", "Fredag", "Lørdag", "Søndag"])
GAMLE = {"retter": "todo.madplan", "lager": "todo.kodlager", "indkob": "todo.indkobsliste_2"}


def _mp(hass: HomeAssistant, skriver: bool = False) -> Madplan:
    e = hass.config_entries.async_loaded_entries(DOMAIN)
    if not e:
        raise ServiceValidationError("Madplanen er ikke sat op")
    if skriver and e[0].runtime_data._laas.locked():  # noqa: SLF001 – planen tager et øjebliksbillede; ændringer imens giver dobbelte dage
        raise ServiceValidationError("Madplanen laves lige nu – prøv igen om et minut")
    return e[0].runtime_data


def registrer(hass: HomeAssistant) -> None:
    async def lav_plan(c: ServiceCall):
        return {"resultat": await _mp(hass).lav_plan("manuel")}

    async def behandl_svar(c: ServiceCall):
        return {"status": await _mp(hass).behandl_svar(c.data.get("svar"), c.data["alt"])}

    async def byt_dage(c: ServiceCall):
        R = _mp(hass, True).lister["retter"]
        r = byt.byt_dage(R.alle("needs_action"), c.data["dag_a"], c.data["dag_b"])
        if r is None:
            raise ServiceValidationError("Begge dage skal have en ret, der ikke er spist")
        for navn, due, besk in r["tilfoej"]:  # de nye lægges på, før de gamle fjernes
            await R.tilfoej(navn, besk, due)
        await R.fjern(r["fjern"])

    async def foreslaa_ret(c: ServiceCall):
        mp = _mp(hass)
        L = mp.lister["lager"].alle("needs_action")
        k = byt.kontekst(mp.lister["retter"].alle(), mp.lister["indkob"].alle(), [p for p in L if lager.sted(p) == "fryser"],
                         mp.t["historik"], c.data["dag"], dt_util.now())
        if k is None:
            raise ServiceValidationError("Dagen har ingen ret, der kan byttes")
        hjemme = [p["summary"] for p in L if lager.sted(p) != "fryser"]
        if hjemme:
            k["hjemme"] = "; ".join(x for x in (k["hjemme"], "; ".join(hjemme)) if x)
        data = await mp.ai("Byt en ret i madplanen", byt.foreslaa_prompt(k, c.data["dag"], c.data.get("oenske"), mp.personer(), mp.portioner()),
                           ai_struktur.BYT_RET)
        res = byt.foreslaa_resultat(data, k["gammel"]["uid"]) if data else None
        if res is None:
            raise ServiceValidationError("AI'en svarede ikke med en hel opskrift – prøv igen")
        return res

    async def gem_ret(c: ServiceCall):
        mp = _mp(hass, True)
        R, I = mp.lister["retter"], mp.lister["indkob"]
        g = byt.gem_ret_tjek(R.alle("needs_action"), I.alle("needs_action"), c.data["dag"], c.data["uid"], c.data["beskrivelse"], c.data.get("fjern"))
        if g is None:
            raise ServiceValidationError("Retten er ændret i mellemtiden, eller opskriften er ikke hel")
        gammel, fjernes = g
        await R.tilfoej(f"{c.data['dag']} - {c.data['navn']}", c.data["beskrivelse"], gammel.get("due"))  # ny før gammel
        await R.fjern([gammel["uid"]])
        for v in c.data.get("tilfoej") or []:
            await I.tilfoej(str(v), plan.AI_VARE)
        if fjernes:
            await I.fjern(fjernes)

    async def en_ret(c: ServiceCall):
        mp = _mp(hass)
        data = await mp.ai("En ret ud fra køleskabet", byt.en_ret_prompt(c.data["har"], c.data.get("oenske"), mp.personer(), mp.portioner()),
                           ai_struktur.EN_RET)
        if data is None:
            raise ServiceValidationError("AI'en svarede ikke – prøv igen")
        return byt.en_ret_resultat(data)

    async def hent_tilbud(c: ServiceCall):
        """Ugens tilbud i ugens butik (eller den angivne) – til priserne på indkøbslisten. Gemmes en dag ad gangen."""
        mp = _mp(hass)
        navn = c.data.get("butik") or mp.t["butik"]
        bid = next((k for k, v in BUTIKKER.items() if navn and v.lower() in navn.lower()), None)
        if bid is None:
            return {"butik": navn, "tilbud": []}
        dag = dt_util.now().date().isoformat()
        if mp.tilbud_cache.get("noegle") != (dag, bid):
            t = await tilbud.raa(async_get_clientsession(hass), bid)
            if not t:  # netværksfejl: gem ikke et tomt svar hele dagen
                return {"butik": BUTIKKER[bid], "tilbud": []}
            mp.tilbud_cache = {"noegle": (dag, bid), "tilbud": t}
        return {"butik": BUTIKKER[bid], "tilbud": mp.tilbud_cache["tilbud"]}

    async def gem_rester(c: ServiceCall):
        mp = _mp(hass)
        mp.t["rester"] = c.data["tekst"].strip()[:255]
        await mp._gem()  # noqa: SLF001

    async def lager_tilfoej(c: ServiceCall):
        navn = f"{c.data['navn'].strip()} {c.data.get('maengde', '').strip()}".strip()
        await _mp(hass).lister["lager"].tilfoej(navn, lager.foerste_linje(c.data["sted"], c.data.get("optoening"), c.data.get("udloeb")))

    async def lager_taget_op(c: ServiceCall):
        L = _mp(hass).lister["lager"]
        p = next((x for x in L.alle() if x["uid"] == c.data["uid"]), None)
        if p is None:
            raise ServiceValidationError("Varen findes ikke på lageret")
        await L.ret(p["uid"], description=lager.taget_op(p, dt_util.now().date()))

    async def registrer_vaegt(c: ServiceCall):
        await _mp(hass).registrer_vaegt(c.data["person"], c.data["kg"])

    async def tabs_koebt(c: ServiceCall):
        mp = _mp(hass, True)
        if not mp.opvasker:
            raise ServiceValidationError("Vælg en opvasker under PHome Madplans indstillinger først")
        await mp.tabs_koebt(c.data["antal"])

    async def tabs_saet(c: ServiceCall):
        mp = _mp(hass, True)
        if not mp.opvasker:
            raise ServiceValidationError("Vælg en opvasker under PHome Madplans indstillinger først")
        await mp.tabs_saet(c.data["antal"])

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
        ("behandl_svar", behandl_svar, {vol.Optional("svar"): cv.string, vol.Optional("alt", default=False): cv.boolean}, S.OPTIONAL),
        ("byt_dage", byt_dage, {vol.Required("dag_a"): DAG, vol.Required("dag_b"): DAG}, S.NONE),
        ("foreslaa_ret", foreslaa_ret, {vol.Required("dag"): DAG, vol.Optional("oenske"): cv.string}, S.ONLY),
        ("gem_ret", gem_ret, {vol.Required("dag"): DAG, vol.Required("uid"): cv.string, vol.Required("navn"): cv.string,
                              vol.Required("beskrivelse"): cv.string, vol.Optional("tilfoej"): [cv.string], vol.Optional("fjern"): [cv.string]}, S.NONE),
        ("en_ret", en_ret, {vol.Required("har"): cv.string, vol.Optional("oenske"): cv.string}, S.ONLY),
        ("butikker", butikker, {}, S.ONLY),
        ("hent_tilbud", hent_tilbud, {vol.Optional("butik"): cv.string}, S.ONLY),
        ("gem_rester", gem_rester, {vol.Required("tekst"): cv.string}, S.NONE),
        ("lager_tilfoej", lager_tilfoej, {vol.Required("navn"): cv.string, vol.Required("sted"): vol.In(lager.STEDER),
                                          vol.Optional("maengde"): cv.string, vol.Optional("optoening"): vol.In(["1", "2", "frost"]),
                                          vol.Optional("udloeb"): cv.date}, S.NONE),
        ("lager_taget_op", lager_taget_op, {vol.Required("uid"): cv.string}, S.NONE),
        ("tabs_koebt", tabs_koebt, {vol.Required("antal"): vol.All(vol.Coerce(int), vol.Range(1, 1000))}, S.NONE),
        ("tabs_saet", tabs_saet, {vol.Required("antal"): vol.All(vol.Coerce(int), vol.Range(0, 1000))}, S.NONE),
        ("registrer_vaegt", registrer_vaegt, {vol.Required("person"): cv.string, vol.Required("kg"): vol.All(vol.Coerce(float), vol.Range(30, 300))}, S.NONE),
    ):
        hass.services.async_register(DOMAIN, navn, f, vol.Schema(schema), supports_response=svar_)
