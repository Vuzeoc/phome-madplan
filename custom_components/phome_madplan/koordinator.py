"""Madplanens motor: tider, spærre, ugeplan, lørdagsspørgsmål, optøning og beskeder.

Overtager automationerne 'Struktur - Ugentlig AI-madplan og indkøb', 'Madplan - lørdag', 'behandl lørdagssvar', 'frigiv ny plan',
'påmind hver time', 'Kødlager - påmind', 'Næste søndag bliver søndag', 'faste varer hver uge' og vægt-automationerne.
Logikken ligger i de rene moduler (plan, svar, lager, byt, prompt, vaegt), som tvillingtestene har bevist ens med YAML'en.
Skygge (standard): alt regnes og skrives i appens egne lister, men der sendes ingen beskeder og lyttes ikke på svarknapper.
"""
from __future__ import annotations

import asyncio
import copy
import logging
import re
from datetime import date, datetime, timedelta

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.event import async_call_later, async_track_state_change_event, async_track_time_change
from homeassistant.helpers.start import async_at_started
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from . import ai_struktur, basis, butik, byt, familie, lager, plan, prompt, svar, tilbud, uge, vaegt, vare
from .const import (
    BESKEDER, BUTIKKER, CONF_AI, CONF_BUTIKKER, CONF_JUSTERING, CONF_OPVASKER, CONF_SKYGGE, DOMAIN, OPV_ENTITET, OPV_GRAENSE, OPV_PAKKE,
    CONF_FAVORITTER, CONF_SPISER_IKKE, CONF_ALLERGIER, CONF_MODULER, STANDARD_MODULER, CONF_TID_HVERDAG, CONF_TID_WEEKEND, STANDARD_TID, CONF_HANDEL, CONF_SPAR_GRAENSE, STANDARD_SPAR, CONF_BUTIK_KM, STANDARD_BUTIK_KM, CONF_SHELFATLAS, CONF_PREJ, CONF_TJEK, TABS_MAERKE, VASK_MIN_S, P_FOEDT, P_KCAL, P_KOEN, P_KUR, P_NAVN, P_NOTIFY,
    P_BESKEDER, P_FRAVAER, P_FRAVAER_START, P_FRAVAER_UGER, P_KALENDER, P_KALENDER_ORD, P_MADPAKKER, P_PERSON, P_PORTION, P_SLUT, P_START, P_TAB, P_VAEGT, SUB_PERSON,
)
from .lister import LISTER, Liste

_LOGGER = logging.getLogger(__name__)
SIDE = "/phome-madplan"
STANDARD = {"svar_givet": False, "afventer": False, "fejlet": False, "rester": "", "udloeb": "", "rester_gaet": "", "butik": "", "begrundelse": "",
            "svar": "", "svar_status": "", "droppet": [], "historik": [], "vaegt": {}, "fliser": {}, "tabs": None, "tabs_sidst": None, "basis": None, "feedback": [], "faste": [], "madpakker": {},
            "uden_ret": {}, "uge_valgt": "", "ferie_meldt": "", "overs": [], "valg": {"laas": [], "spar": False}, "afmeldt": {}, "ret_port": {}}  # ret_port: ret-id → portioner, retten er skrevet til  # uge_valgt: mandagen i den uge, familien sidst har svaret for  # ferie_meldt: ugen, familien sidst har fået at vide er sprunget over  # overs: købt til retter, der ikke blev lavet før en ferie  # afmeldt: dato → {person-id: spiser med (True/False)}
# Lørdag: ét tryk – alt eller ingen blev lavet. Nogle af dem: tryk på beskeden, og vælg dem i panelet (fritekst som reserve)
SVARKNAPPER = [{"action": "MADPLAN_ALT_LAVET", "title": "Alt blev lavet"}, {"action": "MADPLAN_INGEN_LAVET", "title": "Ingen blev lavet"},
               {"action": "MADPLAN_SVAR", "title": "Skriv svar", "behavior": "textInput", "textInputButtonTitle": "Send",
                "textInputPlaceholder": "fx tirsdag og torsdag, kylling 17/11"}]


FOERSTE_PLAN_S = 10 * 60  # så når man at tilføje hele familien først
KOERER = ("run", "running", "on")  # opvaskerens tilstand, mens den vasker (Home Connect: run → finished)


def ai_aarsag(e: BaseException) -> str:
    """Kort, forståelig årsag til et mislykket AI-kald – de almindelige (kvote, nøgle, tid) på dansk, ellers fejlens egen tekst."""
    t = str(e) or type(e).__name__
    lav = t.lower()
    if isinstance(e, TimeoutError):
        return "AI'en svarede ikke i tide"
    if "resource_exhausted" in lav or "quota" in lav:
        return "AI'ens kvote er brugt op – den nulstilles i løbet af døgnet"
    if "api key" in lav or "api_key" in lav or "permission_denied" in lav:
        return "AI-nøglen blev afvist – tjek nøglen i AI-integrationen"
    return t[:200]


class Madplan:
    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.hass, self.entry = hass, entry
        self.lister = {k: Liste(hass, k) for k in LISTER}
        self._store: Store[dict] = Store(hass, 1, f"{DOMAIN}.tilstand")
        self.t: dict = {}
        self.lyttere: list = []
        self.ai_fejl = ""  # årsagen til sidste mislykkede AI-kald – vises i fejlbeskederne
        self._laas = asyncio.Lock()
        self._tilbud_store: Store[dict] = Store(hass, 1, f"{DOMAIN}.tilbud")
        self.tilbud_cache: dict = {}  # kæde → {dag, kilde, tilbud}; gemt på disken, så en genstart ikke bruger af nøglernes kvote
        self._besoeg: dict[str, dict] = {}  # person-id → {id: butik, t0, sendt}
        self.kal_fravaer: dict[str, set[str]] = {}  # person-id → datoer (ÅÅÅÅ-MM-DD), hvor kalenderen har en begivenhed kl. 18
        self._kal_advaret: set[str] = set()
        self._afvist = False  # sidste plan blev afvist: timeforsøgene spørger kun én gang (AI-kvoten)
        self._meldt = False  # fejlbeskeden er sendt – først igen, når en plan er lykkedes
        self._henter: dict[str, asyncio.Task] = {}
        self._tilbud_laas: dict[str, asyncio.Lock] = {}
        self._fejlet: dict[str, datetime] = {}  # område → seneste mislykkede hentning
        self._tabs_laas = asyncio.Lock()

    # ---------- opstart ----------
    async def start(self) -> None:
        for l in self.lister.values():
            await l.indlaes()
        self.t = copy.deepcopy(STANDARD) | (await self._store.async_load() or {})
        self.t["vaegt"] = {k: v for k, v in self.t["vaegt"].items() if k in self.entry.subentries}  # slettet person = vægten væk
        self.tilbud_cache = await self._tilbud_store.async_load() or {}
        self.lister["retter"].lyttere.append(lambda: self._opgave(self._frigiv()))
        for cb, kw in ((self._kl_07, {"hour": 7, "minute": 0}), (self._hver_time, {"minute": 0}), (self._kl_19, {"hour": 19, "minute": 0}),
                       (self._kl_0005, {"hour": 0, "minute": 5}), (self._kl_10, {"hour": 10, "minute": 0})):
            self.entry.async_on_unload(async_track_time_change(self.hass, cb, second=0, **kw))
        if not self.skygge:
            self.entry.async_on_unload(self.hass.bus.async_listen("mobile_app_notification_action", self._svarknap))
        if not self.lister["retter"].punkter and not self.t["historik"] and self.personer():
            # ny bruger: første madplan (fra i dag til søndag) laves lidt efter opsætningen – hver ny person udsætter den
            @callback
            def foerste(_nu: datetime) -> None:
                self._opgave(self.lav_plan("start"))
            self.entry.async_on_unload(async_call_later(self.hass, FOERSTE_PLAN_S, foerste))
        self.lister["indkob"].lyttere.append(self._basis_koebt)
        if o := self.opvasker:
            self.entry.async_on_unload(async_track_state_change_event(self.hass, [o[OPV_ENTITET]], self._opvask))
            self.lister["indkob"].lyttere.append(lambda: self._opgave(self._tabs_liste()))
        pos = [p["person_entity"] for p in self.personer() if p["person_entity"] and "butik" in p["beskeder"]]
        async def ved_start(_hass: HomeAssistant) -> None:
            await self.naeste_sondag()
            await self.opdater_kalender()
            if pos:  # hjemmets område med det samme
                await self._butikker(self.hass.config.latitude, self.hass.config.longitude)
        if pos:
            self.entry.async_on_unload(async_track_state_change_event(self.hass, pos, self._position))
        self.entry.async_on_unload(async_at_started(self.hass, ved_start))

    def _opgave(self, coro) -> None:
        self.entry.async_create_background_task(self.hass, coro, f"{DOMAIN}_opgave")

    @property
    def opvasker(self) -> dict | None:
        o = self.entry.data.get(CONF_OPVASKER) or {}
        return o if o.get(OPV_ENTITET) else None

    @property
    def skygge(self) -> bool:
        return self.entry.data.get(CONF_SKYGGE, True)

    def i_dag(self) -> date:
        return dt_util.now().date()

    def personer(self, dag: date | None = None) -> list[dict]:
        """Familien fra opsætningen, med alder og portion regnet ud i dag (børnene vokser af sig selv). dag: kun dem, der spiser med."""
        d, ud = self.i_dag(), []
        for s in self.entry.subentries.values():
            if s.subentry_type != SUB_PERSON:
                continue
            x = s.data
            if dag and self.modul("hvem") and not self.spiser(s.subentry_id, x, dag)[0]:
                continue
            foedt = date.fromisoformat(x[P_FOEDT])
            ud.append({"id": s.subentry_id, "navn": x[P_NAVN], "alder": familie.alder(foedt, d), "kur": bool(x.get(P_KUR)),
                       "kcal": x.get(P_KCAL), "koen": x.get(P_KOEN), "portion": familie.portion(foedt, d, x.get(P_PORTION)),
                       "madpakker": int(x.get(P_MADPAKKER) or 0),
                       "foedt": foedt, "fast": x.get(P_PORTION), "notify": x.get(P_NOTIFY), "data": dict(x),
                       "beskeder": x.get(P_BESKEDER, list(BESKEDER)), "person_entity": x.get(P_PERSON)})
        return ud

    def spiser(self, pid: str, x: dict, dag: date) -> tuple[bool, str]:
        """Spiser personen aftensmad med den dag? Valg i panelet/tjenesten går forud for kalenderen, der går forud for det faste fravær."""
        valgt = self.t["afmeldt"].get(dag.isoformat(), {}).get(pid)
        if valgt is not None:
            return valgt, "valgt"
        if dag.isoformat() in self.kal_fravaer.get(pid, ()):
            return False, "kalender"
        if familie.fravaer(dag, [uge.NOEGLER.index(k) for k in x.get(P_FRAVAER) or [] if k in uge.NOEGLER],
                           int(x.get(P_FRAVAER_UGER) or 1), date.fromisoformat(x[P_FRAVAER_START]) if x.get(P_FRAVAER_START) else None):
            return False, "fast"
        return True, ""

    def hvem(self) -> dict:
        """Panelet: hvem spiser med de næste 14 dage, og portionerne (kun med modulet Hvem spiser med)."""
        if not self.modul("hvem"):
            return {}
        folk = [(s.subentry_id, s.data) for s in self.entry.subentries.values() if s.subentry_type == SUB_PERSON]
        ud = {}
        for i in range(15):  # i dag + 14 – som planvalg; søndag når næste uge med
            d = self.i_dag() + timedelta(days=i)
            ud[d.isoformat()] = {"port": self.portioner(d), "folk": [[pid, x[P_NAVN], *self.spiser(pid, x, d)] for pid, x in folk]}
        return ud

    async def opdater_kalender(self) -> None:
        """Personernes kalendere (modulet Hvem spiser med): datoer med en begivenhed kl. 18 de næste 15 dage. Kun datoerne gemmes –
        aldrig titlerne. Fejler kalenderen, spiser personen med (planen må ikke stoppe)."""
        ud: dict[str, set[str]] = {}
        hentet: dict[str, list] = {}  # én læsning pr. kalender, også når flere personer deler den
        if self.modul("hvem"):
            fra = dt_util.start_of_local_day(self.i_dag())
            for s in self.entry.subentries.values():
                if s.subentry_type != SUB_PERSON or not (kal := s.data.get(P_KALENDER)):
                    continue
                try:
                    if kal not in hentet:
                        async with asyncio.timeout(20):  # en hængende kalender må ikke holde planen (og låsen) fast
                            svar_ = await self.hass.services.async_call("calendar", "get_events", {"entity_id": kal, "start_date_time": fra.isoformat(),
                                                                        "end_date_time": (fra + timedelta(days=15)).isoformat()}, blocking=True, return_response=True)
                        hentet[kal] = svar_.get(kal, {}).get("events", [])
                        self._kal_advaret.discard(kal)
                    ud[s.subentry_id] = familie.kalender_dage(hentet[kal], s.data.get(P_KALENDER_ORD), self.i_dag(), 15)
                except Exception as e:  # noqa: BLE001 – kalenderen er en valgfri hjælp
                    hentet[kal] = []
                    if kal not in self._kal_advaret:  # ellers samme advarsel hver time, fx for en slettet kalender
                        self._kal_advaret.add(kal)
                        _LOGGER.warning("Madplan: kalenderen %s kunne ikke læses: %s", kal, e)
        if ud != self.kal_fravaer:
            self.kal_fravaer = ud
            for f in self.lyttere:  # panelets "hvem spiser med" følger med
                f()

    async def afmeld(self, person: str, dag: date, med: bool) -> None:
        """Afmeld (eller tilmeld) én person til aftensmaden en dag. Valget gemmes og går forud for kalender og fast fravær –
        undtagen når et tidligere valg trykkes tilbage til det automatiske: så følger dagen igen kalenderen og det faste fravær."""
        if not self.modul("hvem"):
            raise HomeAssistantError("Slå modulet Hvem spiser med til under PHome Madplans indstillinger først")
        if not self.i_dag() <= dag <= self.i_dag() + timedelta(days=14):
            raise HomeAssistantError("Vælg en dag fra i dag og to uger frem")
        s = next((s for s in self.entry.subentries.values() if s.subentry_type == SUB_PERSON
                  and person.strip().lower() in (s.subentry_id.lower(), s.data[P_NAVN].lower())), None)
        if s is None:
            raise HomeAssistantError(f"Ukendt person: {person}")
        am = {d: v for d, v in self.t["afmeldt"].items() if d >= self.i_dag().isoformat()}  # gamle dage ryddes væk
        dagens = am.setdefault(dag.isoformat(), {})
        gl = dagens.pop(s.subentry_id, None)
        self.t["afmeldt"] = am
        if not (gl is not None and gl != med and self.spiser(s.subentry_id, s.data, dag)[0] == med):
            dagens[s.subentry_id] = med
        if not dagens:
            am.pop(dag.isoformat())
        await self._gem()

    def ekstra(self, feedback: bool = True) -> str:
        """Smagsregler (altid) og familiens feedback til AI'en – ens i ugeplan og byt ret (én ret: kun smag)."""
        kur = any(p.get("kur") for p in self.personer())
        return "\n".join(x for x in (prompt.hensyn_tekst(self.entry.data.get(CONF_SPISER_IKKE, ""), self.entry.data.get(CONF_ALLERGIER, "")),
                                     prompt.SMAG, prompt.SPRAEL, prompt.OPSKRIFT, prompt.GRUNDRET if kur else "",
                                     prompt.feedback_tekst(self.t["feedback"]) if feedback else "") if x)

    async def feedback(self, uid: str, slags: str) -> bool:
        """Familiens mening om en ret (Lav igen, For kedelig, For lang tid, Børnene kunne lide). Samme tryk igen fjerner den. → slået til?"""
        r = next((x for x in self.lister["retter"].punkter if x["uid"] == uid), None)
        if r is None:
            raise HomeAssistantError("Retten findes ikke")
        navn = r["summary"].split(" - ", 1)[-1].strip()  # navnet – id'et skifter, når retten byttes
        fb = self.t["feedback"]
        findes = any(f["ret"] == navn and f["type"] == slags for f in fb)
        self.t["feedback"] = ([f for f in fb if not (f["ret"] == navn and f["type"] == slags)]
                              + ([] if findes else [{"ret": navn, "type": slags}]))[-40:]
        await self._gem()
        return not findes

    async def planvalg(self, laas: list[str] | None = None, spar: bool | None = None, dag: date | None = None, grund: str | None = None) -> None:
        """Valg til næste plan (søndag kl. 7 eller "Lav ny plan nu"): låste varer (højst 3), spar-uge og dage uden aftensmad."""
        if laas is not None:
            self.t["valg"]["laas"] = list(dict.fromkeys(x.strip()[:40] for x in laas if x.strip()))[:3]
        if spar is not None:
            self.t["valg"]["spar"] = spar
        if dag is not None:
            if not self.i_dag() <= dag <= self.i_dag() + timedelta(days=14):
                raise HomeAssistantError("Vælg en dag fra i dag og to uger frem")
            if grund:
                self.t["uden_ret"][dag.isoformat()] = grund
            else:
                self.t["uden_ret"].pop(dag.isoformat(), None)
        await self._gem()
        self._ferie_nu()

    async def vaelg_uge(self, mandag: date, valg: str) -> None:
        """Svaret på, om der skal laves madplan i ugen: hel (alle dage), dage (dem, der ikke er slået fra) eller ferie (ingen)."""
        i_dag, dage = self.i_dag(), [(mandag + timedelta(days=i)).isoformat() for i in range(7)]
        if mandag.weekday() or not (i_dag < mandag <= i_dag + timedelta(days=8) or (self.t["afventer"] and mandag == uge.uge_start(i_dag))) or any(
                (r.get("due") or "")[:10] >= dage[0] for r in byt.plan_retter(self.lister["retter"].alle())):
            raise HomeAssistantError("Ugen er allerede begyndt eller har en madplan")
        for d in dage:
            if valg == "hel":
                self.t["uden_ret"].pop(d, None)
            elif valg == "ferie":
                self.t["uden_ret"].setdefault(d, "ingen")
        self.t["uge_valgt"] = dage[0]
        fortrudt = self.t["ferie_meldt"] == dage[0] and any(d not in self.t["uden_ret"] for d in dage)
        if fortrudt:  # er ugen allerede sprunget over (søndag), laves planen næste hele time
            self.t["ferie_meldt"] = ""
            self.t["historik"] = [u for u in self.t["historik"] if u["uge"] != dage[0]]
        await self._gem()
        await self.besked(None, "clear_notification", {"tag": "madplan_uge"}, slags="loerdag")
        if valg == "ferie":
            await self._ferie_besked(mandag)
        elif fortrudt:  # den anden telefon har fået at vide, at der ikke laves en plan
            await self.besked("Madplan", f"Der laves alligevel madplan i ugen fra {mandag:%d/%m}.", slags="plan")
        self._ferie_nu()

    async def _ferie_besked(self, mandag: date) -> None:
        """Én besked pr. uge, uanset om ferien blev valgt, eller dagene blev slået fra én ad gangen."""
        if self.t["ferie_meldt"] == mandag.isoformat():
            return
        self.t["ferie_meldt"] = mandag.isoformat()
        await self._gem()
        await self.besked("Ferie: ingen madplan", f"Alle dage i ugen fra {mandag:%d/%m} er uden aftensmad, så der laves ingen madplan, og der købes ikke ind. "
                          "Jeg spørger igen lørdag. Kommer I hjem før, så slå dagene til under Ugeplan, og tryk Lav ny plan nu.",
                          {"url": f"{SIDE}#ugeplan", "clickAction": f"{SIDE}#ugeplan"}, slags="plan")

    def _ferie_nu(self) -> None:
        """Planen venter, og nu er resten af ugen slået fra: spring den over med det samme – ellers rykkes der hver time."""
        if self.t["afventer"] and self._fri():
            self._opgave(self.lav_plan("frigiv"))

    def flere_butikker(self) -> list[str]:
        """Butikkerne (navne), når familien handler flere steder for at spare mest – ellers tom (én butik om ugen)."""
        navne = self.butik_navne()
        return navne if self.entry.data.get(CONF_HANDEL) == "flere" and len(navne) > 1 else []

    def butik_navne(self) -> list[str]:
        """Alle valgte butikker (panelets tilbudsmatch)."""
        return [BUTIKKER[b] for b in self.entry.data.get(CONF_BUTIKKER, []) if b in BUTIKKER]

    def tider(self) -> tuple[int, int]:
        """Maks minutter for en ret: (mandag–fredag, lørdag–søndag)."""
        return (int(self.entry.data.get(CONF_TID_HVERDAG, STANDARD_TID[0])), int(self.entry.data.get(CONF_TID_WEEKEND, STANDARD_TID[1])))

    def modul(self, navn: str) -> bool:
        """Valgfrie dele (basisvarer, faste, madpakker). Fra = ude af prompt, rytme og panel – data bevares."""
        return navn in self.entry.data.get(CONF_MODULER, STANDARD_MODULER)

    def basis_aktive(self) -> list[str]:
        """Basisvarerne, der forventes hjemme (før listen er sat op, eller med modulet fra: salt, peber og olie)."""
        return basis.aktive(self.t.get("basis") if self.modul("basisvarer") else None)

    def portioner(self, dag: date | None = None) -> float:
        return familie.portioner([(p["foedt"], p["fast"]) for p in self.personer(dag)], self.i_dag(), self.entry.data.get(CONF_JUSTERING, 100))

    async def _gem(self) -> None:
        await self._store.async_save(self.t)
        for f in self.lyttere:
            f()

    async def tilbud_raa(self, bid: str) -> tuple[list[dict], str | None]:
        """Kædens tilbud og kildens navn – hentet højst én gang om dagen pr. kæde. Fejler en kilde eller er tom, prøves den næste;
        fejler alle, beholdes de forrige til i morgen."""
        # Tjek har ingen nøgle, men skal vide hvor: hjemmets placering afrundet til ca. 10 km (aldrig adressen)
        sted = {"latitude": round(self.hass.config.latitude, 1), "longitude": round(self.hass.config.longitude, 1)}
        noegler = {"sa": self.entry.data.get(CONF_SHELFATLAS), "prej": self.entry.data.get(CONF_PREJ), "tjek": sted if self.entry.data.get(CONF_TJEK) else None}
        valg, dag = tilbud.kilder(bid, noegler), self.i_dag().isoformat()
        if not valg:
            return [], None
        async with self._tilbud_laas.setdefault(bid, asyncio.Lock()):  # flere åbne paneler: den første henter, resten får svaret
            c = self.tilbud_cache.get(bid) or {}
            if c.get("dag") != dag or c.get("foerst") != valg[0][0]:  # ny dag eller nøglerne er ændret
                svar = []
                for k, slug in valg:
                    try:
                        t = await tilbud.hent_kaede(async_get_clientsession(self.hass), k, slug, noegler.get(k), self.i_dag())
                    except Exception:  # noqa: BLE001 – et uventet svar fra en kilde må aldrig stoppe madplanen
                        _LOGGER.exception("Madplan: uventet svar fra %s (%s)", tilbud.NAVN[k], slug)
                        t = None
                    if t is not None:
                        svar.append((k, t))
                    if t:
                        break
                # et tomt svar må ikke slette gårsdagens tilbud – planen og panelet skjuler selv de udløbne
                k, t = (svar[-1] if svar and svar[-1][1] else (c["kilde"], c["tilbud"]) if c.get("tilbud") and c.get("kilde") in dict(valg)
                        else svar[-1] if svar else (valg[0][0], []))
                c = {"dag": dag, "foerst": valg[0][0], "kilde": k, "tilbud": t}
                uge_ = (self.i_dag() - timedelta(days=7)).isoformat()
                self.tilbud_cache = {k: v for k, v in self.tilbud_cache.items() if v.get("dag", "") >= uge_} | {bid: c}
                await self._tilbud_store.async_save(self.tilbud_cache)
        return c["tilbud"], tilbud.NAVN[c["kilde"]]

    # ---------- AI og beskeder ----------
    async def ai(self, opgave: str, instruktioner: str, struktur: dict, tid: int = 300) -> dict | None:
        """ai_task.generate_data med den AI, der er valgt i opsætningen. Fejl (også opbrugt gratis-kvote) → None."""
        self.ai_fejl = ""
        try:
            async with asyncio.timeout(tid):
                r = await self.hass.services.async_call("ai_task", "generate_data", {
                    "entity_id": self.entry.data[CONF_AI], "task_name": opgave, "instructions": instruktioner, "structure": struktur},
                    blocking=True, return_response=True)
        except (HomeAssistantError, ValueError, TimeoutError) as e:
            _LOGGER.warning("Madplan: AI-kaldet '%s' fejlede: %r", opgave, e)
            self.ai_fejl = ai_aarsag(e)
            return None
        except Exception as e:  # noqa: BLE001 – en AI-integration, der lader en ukendt fejl slippe ud: som intet svar, med årsagen
            _LOGGER.exception("Madplan: AI-kaldet '%s' fejlede", opgave)
            self.ai_fejl = ai_aarsag(e)
            return None
        if getattr(self.entry, "runtime_data", self) is not self:  # opsætningen er genindlæst imens: de gamle lister må ikke gemmes oven i de nye
            raise HomeAssistantError("Madplan blev genindlæst imens – prøv igen")
        data, fejl = ai_struktur.rens(struktur, (r or {}).get("data"))
        if fejl:  # manglende felter eller forkerte typer: som et svar, der ikke kom – intet ændres
            _LOGGER.warning("Madplan: AI-svaret '%s' kunne ikke bruges: %s", opgave, fejl)
            self.ai_fejl = f"svaret kunne ikke bruges: {fejl}"
        return data

    async def besked(self, titel: str | None, tekst: str, data: dict | None = None, til: list[dict] | None = None, *, slags: str) -> None:
        """slags: plan, loerdag, lager, butik eller vaegt – kun personer, der har valgt den slags, får beskeden."""
        for p in til if til is not None else self.personer():
            if not p.get("notify") or slags not in p.get("beskeder", BESKEDER):
                continue
            if self.skygge:
                _LOGGER.info("Madplan (skygge, sendes ikke) til %s: %s – %s", p["navn"], titel, "(vægt)" if slags == "vaegt" else tekst)
                continue
            domæne, _, tjeneste = p["notify"].rpartition(".")
            try:
                await self.hass.services.async_call(domæne or "notify", tjeneste, {"message": tekst} | ({"title": titel} if titel else {})
                                                    | ({"data": data} if data else {}), blocking=True)
            except Exception as e:  # noqa: BLE001 – en telefon, der ikke svarer, må ikke stoppe resten (continue_on_error i YAML'en)
                _LOGGER.warning("Madplan: besked til %s fejlede: %s", p["navn"], e)

    # ---------- tider ----------
    async def _kl_07(self, nu: datetime) -> None:
        if nu.weekday() == 6:
            if self.modul("faste"):
                await self.faste_rytme()
            if not self._har_plan():  # lavet i nat i hånden: ikke forfra
                await self.lav_plan("sondag")

    def _har_plan(self) -> bool:
        """Ugen, der planlægges nu (søndag: fra i morgen), har allerede en plan eller er sprunget over."""
        return any(u["uge"] == uge.uge_start(self.i_dag()).isoformat() for u in self.t["historik"])

    async def _hver_time(self, nu: datetime) -> None:
        """Mens planen afventer (8–21): lav den, hvis alt er kvitteret eller besvaret – ellers påmind. Også nyt forsøg efter AI-fejl.
        Søndag også de faste varers rytme og selve planen, hvis kl. 7 blev sprunget over (HA nede eller genstartet)."""
        await self.opdater_kalender()
        if nu.weekday() == 6 and 8 <= nu.hour <= 21 and self.modul("faste"):
            await self.faste_rytme()
        if nu.weekday() == 6 and 8 <= nu.hour <= 21 and not self.t["afventer"] and not self._har_plan():
            await self.lav_plan("sondag")  # søndag: uge_start er i morgen – ugen har endnu ingen plan
            return
        if not self.t["afventer"] or not 8 <= nu.hour <= 21:
            return
        if self.t["svar_givet"] or self.t["fejlet"] or self._fri() or not svar.mangler(self.lister["retter"].alle("needs_action"), self.i_dag()):
            await self.lav_plan("frigiv")
        else:
            await self.paamind()

    async def _kl_19(self, nu: datetime) -> None:
        if nu.weekday() == 5:
            await self.loerdag()
        if self.lister["lager"].alle("needs_action"):
            await self.lager_paamind()
        if nu.weekday() == 6:
            await self._vejedag()

    async def _kl_10(self, nu: datetime) -> None:
        if nu.weekday() == 6:
            await self._vejedag()

    async def _kl_0005(self, nu: datetime) -> None:
        await self.naeste_sondag()
        for f in self.lyttere:  # ny dag: vægtplanens og "I aften"s tal skifter, selv om intet er gemt
            f()

    async def _frigiv(self) -> None:
        """Planen afventer, og nu er alt krydset af eller besvaret → lav den (tidl. 'Madplan - frigiv ny plan')."""
        if self.t["afventer"] and (
                self.t["svar_givet"] or not svar.mangler(self.lister["retter"].alle("needs_action"), self.i_dag())):
            await self.lav_plan("frigiv")

    # ---------- ugeplanen ----------
    def _ugen(self) -> tuple[date, int]:
        """Planens mandag og første dag. Midt i ugen (første plan, eller lavet igen): kun dagene fra i dag – fra i morgen, når
        aftensmaden er spist (efter kl. 17). Søndag: mandag er i morgen → 0 (hel uge)."""
        i_dag = self.i_dag()
        us = uge.uge_start(i_dag)
        return us, max(0, (i_dag + timedelta(days=1 if dt_util.now().hour >= 17 else 0) - us).days)

    def _uden(self, us: date, dage: tuple[str, ...]) -> tuple[dict, dict]:
        """Dagene uden aftensmad {dag: grund} og dagene, hvor kun nogle spiser med {dag: (portioner, navne)}."""
        uden = {k: prompt.grund_tekst(g if p_ else "ingen", p_) for i, k in enumerate(uge.NOEGLER)  # rester, men ingen spiser med = ingen
                if k in dage and (g := self.t["uden_ret"].get((us + timedelta(days=i)).isoformat())) in prompt.GRUNDE
                and ((p_ := self.portioner(us + timedelta(days=i))) or True)}
        hele, dag_port = self.portioner(), {}  # Hvem spiser med: færre (eller ingen) spiser med nogle dage
        for i, k in enumerate(uge.NOEGLER):
            if k in dage and k not in uden and (p_ := self.portioner(dt := us + timedelta(days=i))) != hele:
                if navne := [p["navn"] for p in self.personer(dt)]:
                    dag_port[k] = (p_, navne)
                else:
                    uden[k] = prompt.grund_tekst("ingen", 0)
        return uden, dag_port

    def _fri(self) -> bool:
        """Ferie: ingen af de dage, planen skal laves til, har aftensmad."""
        us, fra = self._ugen()
        return len(self._uden(us, uge.NOEGLER[fra:])[0]) == 7 - fra

    def _gamle_retter(self, madplan: list[dict], us: date, fra: int) -> list[str]:
        """Retterne, der fjernes. Midt i ugen bliver DENNE uges retter før planens første dag stående (spist eller i aften)."""
        gamle_r = plan.gamle_retter(madplan, self.i_dag())
        if fra:
            start = (us + timedelta(days=fra)).isoformat()
            gamle_r = [r["uid"] for r in madplan if r["uid"] in gamle_r and not us.isoformat() <= (r.get("due") or "")[:10] < start]
        return gamle_r

    async def _spring_over(self, us: date, fra: int) -> str:
        """Ferie: ingen madplan og ingen rykkere. Er den gamle uge besvaret, ryddes den som ved en ny plan, og det købte huskes til næste
        plan. Er den ikke, bliver den stående, og der spørges igen lørdag."""
        R, I, L, t = self.lister["retter"], self.lister["indkob"], self.lister["lager"], self.t
        i_dag, start = self.i_dag(), (us + timedelta(days=fra)).isoformat()
        if besvaret := t["svar_givet"] or not svar.mangler(R.alle("needs_action"), i_dag):
            madplan, indkob = R.alle(), I.alle()
            t["overs"] = list(dict.fromkeys([*t["overs"], *plan.koebt_til_overs(indkob, madplan, i_dag),
                                             *(l for d in t["droppet"] for l in d.get("koebt") or [] if not plan.er_koed(l))]))
            t["droppet"] = [d | {"koebt": []} for d in t["droppet"] if d.get("koed") and d.get("koed_til", "") >= start]  # kød, der stadig holder
            for p in plan.ledige_pakker(L.alle("needs_action"), madplan, i_dag):
                if plan.BRUGES.search(p.get("description") or ""):
                    L.saet(p["uid"], description=lager.frigiv(p))
            R.slet(self._gamle_retter(madplan, us, fra))
            I.slet(plan.gamle_varer(indkob))
        for b in t["faste"]:  # ferien blev valgt, efter at rytmen satte varen på listen: af igen, og på næste gang
            if b.get("auto") and b["status"] == basis.MANGLER:
                b["status"], b["auto"] = basis.HJEMME, False
                I.slet([p["uid"] for p in self._basis_varer(b["id"]) if p["status"] == "needs_action"])
        t["rester"], t["uge_valgt"] = plan.rester_fra(t["rester"], t["udloeb"], start, ferie=True), us.isoformat()
        if not any(u["uge"] == us.isoformat() for u in t["historik"]):  # ellers prøves planen igen hver time søndag
            t["historik"] = [{"uge": us.isoformat(), "retter": []}, *t["historik"]][:4]
        t["uden_ret"] = {d: g for d, g in t["uden_ret"].items() if d >= us.isoformat()}
        t["afventer"], t["svar_givet"] = True, besvaret  # genstart midt i gemningen: prøv igen næste hele time (som ved en ny plan)
        await self._store.async_save(t)
        for liste in (L, R, I):  # lageret først: et nyt forsøg kan kun frigive pakkerne, mens de gamle retter findes
            await liste.gem()
        t["afventer"] = t["svar_givet"] = t["fejlet"] = self._meldt = self._afvist = False
        await self._gem()
        for tag in ("madplan_lavet", "madplan_uge"):
            await self.besked(None, "clear_notification", {"tag": tag}, slags="loerdag")
        await self._ferie_besked(us)
        _LOGGER.info("Madplan: ugen fra %s springes over (ingen dage med aftensmad)", us)
        return f"ferie – ingen madplan i ugen fra {us:%d/%m}"

    async def lav_plan(self, kilde: str) -> str:
        """Ugens plan. kilde 'sondag' har spærren; 'frigiv' og 'manuel' omgår den (som automation.trigger i YAML'en)."""
        if self._laas.locked():
            return "kører allerede"
        async with self._laas:
            try:
                return await self._lav_plan(kilde)
            except Exception as e:  # noqa: BLE001 – en uventet fejl (fx et ændret tilbuds-API) må ikke stoppe ugens plan til næste søndag
                _LOGGER.exception("Madplan: planen kunne ikke laves")
                for liste in self.lister.values():  # en halv plan i hukommelsen må ikke blive gemt af næste flueben – tilbage til disken
                    await liste.indlaes()
                aarsag = f"{type(e).__name__}: {e}"[:200]
                if not self._meldt:  # én besked – ikke en hver time
                    self._meldt = True
                    await self.besked("Madplanen kunne ikke laves", f"Der skete en uventet fejl ({aarsag}). Den gamle madplan og indkøbsliste er "
                                      "beholdt. Jeg prøver automatisk igen hver hele time kl. 8-21.", slags="plan")
                self.t["afventer"] = self.t["fejlet"] = True  # nye retter, der nåede at komme på, fjernes som gamle ved næste forsøg
                await self._gem()
                return f"uventet fejl ({aarsag}) – prøver igen hver time"

    async def _lav_plan(self, kilde: str) -> str:
        R, I, L = self.lister["retter"], self.lister["indkob"], self.lister["lager"]
        i_dag, nu = self.i_dag(), dt_util.now()
        us, fra = self._ugen()
        await self.opdater_kalender()
        dage = uge.NOEGLER[fra:]
        uden, dag_port = self._uden(us, dage)
        plan_dage = tuple(k for k in dage if k not in uden)
        if not plan_dage and kilde in ("sondag", "frigiv"):  # før spærren: på ferie rykkes der ikke for svar
            return await self._spring_over(us, fra)
        if kilde == "sondag" and svar.mangler(R.alle("needs_action"), i_dag) and not self.t["svar_givet"]:
            self.t["afventer"], self.t["fejlet"] = True, False
            await self._gem()
            await self.paamind()
            return "venter på, at ugens retter bliver krydset af eller besvaret"
        if not self.personer():
            return "tilføj mindst én person under PHome Madplan først"
        if not plan_dage:
            return "ingen dage med aftensmad at planlægge"
        valgte = [b for b in self.entry.data[CONF_BUTIKKER] if b in BUTIKKER]
        tl = tilbud.plan_linjer({b: (await self.tilbud_raa(b))[0] for b in valgte}, i_dag)
        _LOGGER.info("Madplan: tilbud hentet for %s: %s tilbud", us, sum(len(x) for x in tl.values()))
        madplan, indkob = R.alle(), I.alle()
        sidste = plan.sidste_uge(madplan, i_dag, self.t["historik"], us)
        # droppede retter tæller som ikke lavede: deres købte varer er hjemme (kød/fisk kun med en sidste dag)
        dr = self.t["droppet"]
        hl = "\n".join(x for x in (plan.hjemme_linjer(indkob, madplan, i_dag),
                                   *(f"- {l} ({d['dag']})" for d in dr for l in d.get("koebt") or [] if not plan.er_koed(l))) if x)
        # efter en ferie er det købt for mindst to uger siden: AI'en får det at vide, og det trækkes ikke fra indkøbslisten
        ferie = bool(self.t["historik"]) and not self.t["historik"][0]["retter"]
        gammelt = "\n".join(x for x in (hl if ferie else "", *(f"- {x}" for x in self.t["overs"])) if x)
        sikkert = "" if ferie else hl
        hl = "\n".join(x for x in (sikkert, gammelt and "UNDTAGELSE – dette er købt før ferien og er IKKE sikkert hjemme: regn kun med det, der kan holde sig så længe (fx ris, løg og krydderier). "
                                                        f"Bruger en ret noget af det andet, SKAL det på indkøbslisten:\n{gammelt}") if x)
        start = (us + timedelta(days=fra)).isoformat()
        ledige = plan.ledige_pakker(L.alle("needs_action"), madplan, i_dag)
        udl_pk = [(p["summary"], u) for p in ledige if (u := plan.udloebet(p, i_dag))]
        pk, lager_hjemme = lager.opdel([p for p in ledige if not plan.udloebet(p, i_dag)])
        rester = "; ".join(x for x in (plan.rester_fra(self.t["rester"], self.t["udloeb"], start).strip(), lager_hjemme, *(d["koed"] for d in dr if d.get("koed") and d.get("koed_til", "") >= start)) if x)
        personer = self.personer()
        tekst = prompt.ugeplan(uge_start=us, i_dag=i_dag, personer=personer, portioner=self.portioner(),
                               butikker=[BUTIKKER[b] for b in valgte], tilbud={BUTIKKER[b]: tl[b] for b in valgte}, madplan=madplan,
                               indkob=indkob, hjemme_linjer=hl, rester=rester, pakker=pk,
                               tidligere_uger=plan.tidligere_uger(self.t["historik"], us, {f["ret"] for f in self.t["feedback"] if f["type"] == "favorit"}), favoritter=self.entry.data.get(CONF_FAVORITTER, ""),
                               dage=dage, basisvarer=self.basis_aktive(), tider=self.tider(), uden=uden, dag_portioner=dag_port, flere=bool(self.flere_butikker()), graense=int(self.entry.data.get(CONF_SPAR_GRAENSE, STANDARD_SPAR)),
                               ekstra="\n".join(x for x in (self.ekstra(), prompt.valg_tekst(self.t["valg"]["laas"], self.t["valg"]["spar"]), prompt.ny_ret_tekst(sidste)) if x))
        struktur = {k: v for k, v in copy.deepcopy(ai_struktur.UGEPLAN).items() if k not in uge.NOEGLER or k in plan_dage}
        hverdage = [uge.NAVNE[uge.NOEGLER.index(k)] for k in dage if uge.NOEGLER.index(k) < 5]
        faste_navne = [b["navn"] for b in self.t["faste"]] if self.modul("faste") else []  # hjemme eller allerede på listen
        if self.modul("madpakker") and hverdage and any(p["madpakker"] for p in personer):
            tekst += "\n\n" + prompt.madpakke_tekst(personer, hverdage, faste_navne)
            struktur |= copy.deepcopy(ai_struktur.MADPAKKER)
        flere = self.flere_butikker()
        struktur["butik"]["description"] = (f"Ugens butikker adskilt med ' + ' (fx '{' + '.join(flere[:2])}') – kun blandt {', '.join(flere)}." if flere
                                            else f"Den valgte butik for ugen – præcis {' eller '.join(BUTIKKER[b] for b in valgte)}.")
        data = await self.ai("Familiens ugentlige madplan", tekst, struktur)
        if g := plan.ligner(sidste, data):
            _LOGGER.warning("Madplanen gentog sidste uges retter (%s). Spørger igen.", ", ".join(g))
            data = await self.ai("Familiens ugentlige madplan (nyt forsøg)", f"{tekst}\n\nVIGTIGT, NYT FORSØG: Dit første forslag gentog disse "
                                 f"retter fra de sidste uger: {', '.join(g)}. Lav en helt ny plan, hvor INGEN ret ligner disse: "
                                 f"{', '.join(sidste)}. Kødet fra pakkerne må gerne være det samme, men i en anden slags ret med andet tilbehør.", struktur) or data
        har_hjemme = bool(pk or rester.strip() or hl.strip())
        if data is not None and not g and not self._afvist and (fejl := plan.plan_fejl(data, plan.varer(data.get("indkobsliste")), plan_dage, har_hjemme=har_hjemme)):
            _LOGGER.warning("Madplan: AI-svaret blev afvist (%s, %d tegn). Spørger igen.", fejl, len(str(data)))
            data = await self.ai("Familiens ugentlige madplan (nyt forsøg)", f"{tekst}\n\nVIGTIGT, NYT FORSØG: Dit første svar blev afvist, fordi "
                                 f"{fejl}. Skriv HVER dag som en hel opskrift med retten, INGREDIENSER med mængder, FREMGANGSMÅDE i trin og "
                                 "portionerne som i formatet ovenfor – og indkøbslisten med én vare og mængde på hver linje.", struktur) or data
        stadig = plan.ligner(sidste, data)
        varer = plan.varer((data or {}).get("indkobsliste"))
        aarsag = (self.ai_fejl or "intet svar") if data is None else plan.plan_fejl(data, varer, plan_dage, har_hjemme=har_hjemme)
        if aarsag:
            _LOGGER.warning("Madplan: planen kunne ikke laves: %s (%d tegn i svaret)", aarsag, len(str(data or "")))
            self._afvist = data is not None
            self.t["afventer"] = self.t["fejlet"] = True  # først: så prøves der igen hver time, uanset om beskeden når frem
            await self._gem()
            if not self._meldt:
                self._meldt = True
                await self.besked("Madplanen kunne ikke laves", f"AI'en svarede ikke med en hel madplan ({aarsag}). Den gamle madplan og indkøbsliste er "
                                  "beholdt. Jeg prøver automatisk igen hver hele time kl. 8-21.", slags="plan")
            return f"AI'en svarede ikke med en hel madplan ({aarsag}) – den gamle er beholdt"
        self._afvist = False
        if tynde := plan.tynde_opskrifter({k: data[k] for k in plan_dage}):  # højst ét ekstra kald – uden brugbart svar beholdes planen
            ny = await self.ai("Opskrifter med mere smag", prompt.bedre_tekst({k: data[k] for k in tynde}, tynde, data["indkobsliste"],
                                                                              self.basis_aktive(), self.ekstra(feedback=False)),
                               copy.deepcopy(ai_struktur.bedre(tynde)))
            bedre = byt.flet_bedre(data, ny, tynde) if ny else None
            _LOGGER.info("Madplan: tynde opskrifter (%s) %s", "; ".join(f"{k}: {', '.join(f)}" for k, f in tynde.items()), "skrevet om" if bedre else "beholdt")
            data = bedre or data
            varer = plan.varer(data["indkobsliste"])
        hvor = {vare.dele(v)[0]: b for v in varer if (b := vare.butik_af(v, flere))}  # flere steder: varens butik (overlever filtrene)
        if flere and (tags := [b for b in hvor.values()]):  # ugens butikker = dem, varerne faktisk står med (flest varer først)
            data["butik"] = " + ".join(sorted(set(tags), key=lambda b: (-tags.count(b), flere.index(b))))
        varer = plan.hjemme_filter(varer, sikkert, rester, self.basis_aktive())
        varer = plan.flet_varer(varer, plan.hjemme_filter(plan.ikke_koebt(indkob, data, varer), sikkert, rester, self.basis_aktive()))
        ll = plan.lager_linjer(data, pk)
        lb = [b for b in plan.lager_brug(ll, pk, data, us, i_dag) if plan.BRUGES.search(b["beskrivelse"])]  # ikke en pakke på en dag uden ret
        nok = plan.lager_raekker(pk, plan_dage)
        nulstil, for_sent, kf = plan.kod_nulstil(pk, lb), plan.kod_for_sent(pk, lb, us), plan.kod_fjernet(varer, pk, None if nok else data)
        ul = plan.kod_uden_lager(data, ll, pk) if nok else []
        varer = [v for v in varer if v not in kf]
        data, udl_besked = plan.udloeb_kontrol(data, self.t["udloeb"], us)
        if len(self._uden(us, dage)[0]) == len(dage):  # Ferie valgt, mens AI'en tænkte
            return await self._spring_over(us, fra)
        # Herfra rettes alt i hukommelsen på listerne, SOM DE ER NU (ingen await), så det, familien ændrede under AI-kaldet
        # (byttede dage, nye varer, kød taget op), bevares, og ingen ser en halv plan. Derefter gemmes hver liste én gang.
        madplan, indkob, nu_lager = R.alle(), I.alle(), {p["uid"]: p for p in L.alle()}
        gamle_r, gamle_v = self._gamle_retter(madplan, us, fra), plan.gamle_varer(indkob)
        ret_navn, nye_port = {}, {}  # rettens navn → (id, dato) – udløbskontrollen kan have byttet dagene, efter at lageret blev fordelt
        for i, k in enumerate(uge.NOEGLER):
            if k in plan_dage:
                dato = (us + timedelta(days=i)).isoformat()
                ret_navn[uge.trunc90(plan.ret_navn(data[k]))] = (uid_ := R.ny(plan.ret_titel(k, data[k], i_dag), plan.beskrivelse(data[k]), dato), dato)
                nye_port[uid_] = self.portioner(us + timedelta(days=i))
        madpakker = self.t["madpakker"]
        nye = {I.ny(vare.med_butik(v, hvor.get(vare.dele(v)[0]), flere), plan.AI_VARE) for v in varer}
        if "madpakker" in struktur:  # madpakkens ekstra varer – minus det, der er hjemme (basisvarer og faste varer)
            for v in plan.hjemme_filter(plan.varer(data.get("madpakke_indkob")), sikkert, rester, self.basis_aktive() + faste_navne):
                fælles = next(((p["uid"], s) for p in I.punkter if p["uid"] in nye and (s := vare.laeg_sammen(p["summary"], v))), None)
                if fælles:
                    I.slet([fælles[0]])
                I.ny(vare.med_butik(fælles[1], hvor.get(vare.dele(v)[0]), flere) if fælles else v, plan.AI_MADPAKKE)
            madpakker = {d: m for d, m in madpakker.items() if us.isoformat() <= d < start} | plan.madpakker(data.get("madpakker"), us)
        R.slet(gamle_r)
        I.slet(gamle_v)
        for b in lb:
            if (p := nu_lager.get(b["uid"])) is not None:
                dato, ret = plan.BRUGES.findall(b["beskrivelse"])[0]
                uid, dato = ret_navn.get(ret.strip(), (None, dato))
                L.saet(b["uid"], description=lager.reserver(p, dato, ret, uid))
        for uid in nulstil:
            if (p := nu_lager.get(uid)) is not None:
                L.saet(uid, description=lager.frigiv(p))
        gl = (i_dag - timedelta(days=30)).isoformat()  # brugte pakker gemmes ikke for evigt
        L.slet([p["uid"] for p in L.punkter if p["status"] == "completed" and (p.get("completed") or "")[:10] < gl])
        foer = next((u["retter"] for u in self.t["historik"] if u["uge"] == us.isoformat()), [])[:fra] if fra else []
        historik = ([{"uge": us.isoformat(), "retter": foer + plan.historik_retter(data)}]
                    + [u for u in self.t["historik"] if u["uge"] != us.isoformat()])[:4]
        for uid in plan.hver_uge(I.alle("completed")):
            I.saet(uid, status="needs_action")
        # først her, hvor intet mere kan fejle: ellers var familiens note væk, selv om planen ikke blev til noget
        self.t.update(historik=historik, madpakker=madpakker, butik=str(data.get("butik") or "").strip()[:80], droppet=[], begrundelse=str(data.get("begrundelse") or "").strip()[:255],
                      rester_gaet=str(data.get("gaettede_rester") or "").replace("\n", " ").strip()[:255], rester="", udloeb="", overs=[],
                      valg={"laas": [], "spar": False},  # valgene gælder én plan
                      uden_ret={d: g for d, g in self.t["uden_ret"].items() if d >= us.isoformat()},
                      ret_port={u: p for u, p in self.t["ret_port"].items() if u in {r["uid"] for r in R.punkter}}
                      | nye_port)
        # Genstart eller fejl midt i gemningen: tilstanden siger "lav planen igen" (næste hele time), indtil alle lister er gemt.
        self.t["afventer"] = self.t["svar_givet"] = True
        await self._store.async_save(self.t)
        for liste in (L, R, I):  # lageret først: et nyt forsøg kan kun frigive de gamle retters pakker, mens retterne findes
            await liste.gem()
        self.t["afventer"] = self.t["svar_givet"] = self.t["fejlet"] = self._meldt = False
        await self._gem()
        if ferie and self.modul("faste"):  # hjem før tid: de faste varer blev sprunget over søndag
            await self.faste_rytme()
        for tag in ("madplan_lavet", "madplan_uge"):  # knapperne gjaldt den gamle uge
            await self.besked(None, "clear_notification", {"tag": tag}, slags="loerdag")
        if stadig:
            await self.besked("Madplanen ligner de sidste uger", f"Selv efter et nyt forsøg minder disse retter om dem, I lige har fået: {', '.join(stadig)}. "
                              "Lav madplanen igen, hvis I vil have nye.", slags="plan")
        butik = str(data.get("butik") or "?").strip()
        await self.besked(f"Ny madplan klar · handl i {butik}", f"Familiens madplan for {f'ugen fra {us.isoformat()}' if not fra else uge.NAVNE[fra].lower() + ' til søndag'} er klar. "
                          f"{'Alle' if len(plan_dage) == 7 else 'De'} {len(plan_dage)} opskrifter og "
                          "indkøbslisten er opdateret. Sæt flueben, når varerne kommer i kurven.", {"url": f"{SIDE}#indkob", "clickAction": f"{SIDE}#indkob"}, slags="plan")
        if udl_besked.strip():
            await self.besked("Madplan · udløbsdato", udl_besked, slags="plan")
        if af := plan.allergi_fund(data, varer, self.entry.data.get(CONF_ALLERGIER, "")):
            await self.besked("Madplan · allergi", "Et af jeres allergi-ord står i den nye plan – se efter, og byt retten, hvis det er rigtigt: "
                              + "; ".join(af) + ".", {"url": SIDE, "clickAction": SIDE}, slags="plan")
        if udl_pk:
            await self.besked("Madplan · lager", "Udløbet og ikke med i planen – tjek dem, eller smid dem ud: "
                              + "; ".join(f"{n} (udløb {date.fromisoformat(u):%d/%m})" for n, u in udl_pk) + ".", slags="lager")
        if pk and (len(lb) < len(ll) or not lb or kf or for_sent or ul):
            await self.besked("Madplan · lager", plan.lager_besked(ll, lb, kf, for_sent, ul), slags="lager")
        if lb and nu.hour >= 19:
            await self.lager_paamind()
        return f"ny plan for ugen fra {us.isoformat()} · {butik}"

    # ---------- lørdag, svar og påmindelser ----------
    async def loerdag(self) -> None:
        self.t["svar_status"] = ""
        await self._gem()
        retter = [r["navn"] for r in svar.retter_at_kvittere(self.lister["retter"].alle(), self.i_dag()) if not r["lavet"]]  # markeret som lavet = lavet
        if retter:
            await self.besked("Madplan: blev alt lavet?", "Ikke markeret som lavet:\n" + "\n".join(f"• {r}" for r in retter)
                              + "\nTryk Alt blev lavet eller Ingen blev lavet. Var det kun nogle af dem, så tryk på beskeden, og vælg dem.\nDet, I har krydset af som købt, kommer med i næste plan. Købt kød og fisk, der ikke ligger i fryseren, regnes som kasseret.",
                              {"tag": "madplan_lavet", "actions": SVARKNAPPER, "url": f"{SIDE}#svar", "clickAction": f"{SIDE}#svar"}, slags="loerdag")
        else:
            await self._spoerg_uge()

    async def _spoerg_uge(self, foran: str = "") -> bool:
        """Lørdag, når ugens retter er kvitteret: skal der laves madplan til hele næste uge? Intet svar = plan til de dage, der ikke er
        slået fra. Android viser højst tre knapper, så spørgsmålet er sin egen besked. → sendt?"""
        i_dag = self.i_dag()
        us = i_dag + timedelta(days=7 - i_dag.weekday())
        uden = self._uden(us, uge.NOEGLER)[0]
        if self.t["uge_valgt"] == us.isoformat() or len(uden) == 7:
            return False
        n = 7 - len(uden)
        fri = ", ".join(uge.NAVNE[i].lower() for i, k in enumerate(uge.NOEGLER) if k in uden)
        sp = f"Uden aftensmad: {fri}. Skal der laves madplan til de andre {n} dage?" if uden else "Skal der laves madplan til hele ugen?"
        await self.besked(f"Madplan: ugen fra {us:%d/%m}", f"{foran}\n{sp}\nSkal I kun bruge nogle af dagene, så tryk Vælg dage. Svarer I ikke, laves planen søndag kl. 7.".strip(),
                          {"tag": "madplan_uge", "url": f"{SIDE}#uge", "clickAction": f"{SIDE}#uge", "actions": [
                              {"action": f"MADPLAN_{'DAGE' if uden else 'HEL'}_{us}", "title": f"Ja, {n} {'dag' if n == 1 else 'dage'}" if uden else "Hel uge"},
                              {"action": "URI", "title": "Vælg dage", "uri": f"{SIDE}#uge"},
                              {"action": f"MADPLAN_FERIE_{us}", "title": "Ferie"}]}, slags="loerdag")
        return True

    async def paamind(self) -> None:
        mangler = svar.mangler(self.lister["retter"].alle("needs_action"), self.i_dag())
        await self.besked("Madplanen venter på jer", ("Den nye madplan laves først, når ugens retter er krydset af, eller I har svaret, hvad der er "
                          "tilbage. Mangler:\n" + "\n".join(mangler) + "\nBlev ingen af dem lavet, så tryk Ingen blev lavet. Købt kød og fisk, der ikke ligger i fryseren, regnes så som kasseret.\nEr I på ferie, så tryk på beskeden, og vælg Ferie.").strip(),
                          {"tag": "madplan_lavet", "actions": SVARKNAPPER, "url": f"{SIDE}#svar", "clickAction": f"{SIDE}#svar"}, slags="loerdag")

    async def behandl_svar(self, tekst_: str | None, alt: bool = False, ikke_valgt: list[str] | None = None,
                           hjemme: list[str] | None = None, udloeb_valgt: dict | None = None, ingen: bool = False) -> str:
        """Lørdagssvaret: AI'en tolker fritekst → ikke lavede dage, rester og udløbsdatoer. Uklare svar ændrer intet.
        Valgt i panelet (ikke_valgt + hjemme + udløb pr. vare) bruges som det er – uden AI. ingen = ingen af de åbne retter blev lavet."""
        R, i_dag = self.lister["retter"], self.i_dag()
        t = svar.tekst(tekst_)
        retter = svar.retter_at_kvittere(R.alle(), i_dag)
        if ikke_valgt is None and not alt and (ingen or svar.uden_indhold(t)):  # intet at tilføje: det, der ikke er krydset af, blev ikke lavet
            ikke_valgt = [r["dag"] for r in retter if not r["lavet"]]
        ikke, rester, udloeb = [], (self.t["rester"] if alt else ""), (self.t["udloeb"] if alt else "")
        if ikke_valgt is not None and not alt:
            ikke = [d.lower() for d in ikke_valgt]
            # lægges oven i det, familien allerede har skrevet ("Det ved vi er hjemme" og tidligere svar) – samme linje kun én gang
            def oveni(gl: str, nye: list[str]) -> str:
                return "; ".join(dict.fromkeys(x.strip() for x in [*gl.split(";"), *nye] if x.strip()))[:250]
            rester = oveni(self.t["rester"], hjemme or [])
            udloeb = oveni(self.t["udloeb"], [f"{v.strip()}={d}" for v, d in (udloeb_valgt or {}).items() if v.strip()])
            t = "Valgt: " + (", ".join(ikke) or "alt lavet")
        self.t["svar"] = ("Alt er lavet" if alt else t)[:255]
        if not alt and ikke_valgt is None:
            if not t:
                self.t["svar_status"] = "Skriv først hvilke retter I ikke fik lavet, tryk 'Alt blev lavet' eller 'Ingen blev lavet'."
                await self._gem()
                return self.t["svar_status"]
            self.t["svar_status"] = "AI'en læser svaret …"
            await self._gem()
            ai = await self.ai("Madplan lørdagssvar", svar.prompt(i_dag, retter, t, self.t["rester"], self.t["udloeb"]), ai_struktur.SVAR)
            if ai is None:  # AI'en er nede eller kvoten brugt op – svaret kan være helt fint
                self.t["svar_status"] = f"AI'en svarede ikke brugbart ({self.ai_fejl}), så svaret er ikke læst. Intet er ændret – prøv igen om lidt."
                await self._gem()
                return self.t["svar_status"]
            if self._laas.locked() or [r["uid"] for r in svar.retter_at_kvittere(R.alle(), i_dag)] != [r["uid"] for r in retter]:
                self.t["svar_status"] = "Madplanen er lavet imens, så svaret er ikke brugt."  # den anden telefon svarede først
                await self._gem()
                return self.t["svar_status"]
            forstaaet, ikke, rester, udloeb = svar.tolk(ai)
            if not forstaaet:
                self.t["svar_status"] = svar.ikke_forstaaet(t)
                await self._gem()
                return self.t["svar_status"]
        self.t.update(rester=rester, udloeb=udloeb, svar_status=svar.status(ikke, rester), svar_givet=True)  # først: gem() herunder kan starte planen
        for r in retter:
            R.saet(r["uid"], status="needs_action" if r["dag"] in ikke else "completed")
        await R.gem()
        await self._gem()
        await self.besked(None, "clear_notification", {"tag": "madplan_lavet"}, slags="loerdag")
        _LOGGER.info("Madplan: lørdagssvar gemt, %s retter ikke lavet", len(ikke))
        self._opgave(self._frigiv())
        return self.t["svar_status"]

    async def drop_ret(self, dag: str, uid: str, fjern: list[str], udloeb: date | None = None, rest: str = "", portioner: int | None = None) -> dict:
        """Dagens ret laves ikke alligevel. Retten fjernes, de varer, kun den skulle bruge og ikke er købt, kommer af listen, og dens pakker
        frigives. Det købte er hjemme og kommer med i næste plan (kød/fisk kun med en sidste dag). AI'en giver ét forslag til de købte varer.
        rest: familien spiser i stedet rester af en anden ret (ca. portioner)."""
        R, I, L = self.lister["retter"], self.lister["indkob"], self.lister["lager"]

        def find() -> dict | None:
            return next((x for x in R.alle("needs_action") if x["uid"] == uid and x["summary"].startswith(f"{dag} - ")
                         and (x.get("description") or "").startswith(plan.AI_RET)), None)

        if (r := find()) is None:
            raise HomeAssistantError("Retten er ændret i mellemtiden")
        navn, due = r["summary"].split(" - ", 1)[1], (r.get("due") or "")[:10]
        koebt = plan.ret_koebt(I.alle(), r)  # kun det købte er hjemme – ikke kød fra lageret (pakken frigives)
        andre = [f"{x['summary']}: {plan.ingredienser(x['description']).strip()}" for x in byt.plan_retter(R.alle("needs_action")) if x["uid"] != uid and (x.get("due") or "")[:10] > due]
        ud = udloeb.isoformat() if udloeb else ""
        data = await self.ai("Madplan droppet ret", prompt.drop_prompt(dag, navn, ", ".join(koebt)[:600], andre, ud), ai_struktur.DROP,
                             tid=30) if koebt else None  # familien venter ved komfuret – ellers det faste svar
        forslag = (str((data or {}).get("forslag") or "").strip()[:200] or "De købte varer er gemt til næste madplan.") if koebt else \
            "Intet til retten er købt endnu – dens varer er taget af indkøbslisten."
        if (r := find()) is None:  # ændret af en anden telefon, mens AI'en tænkte
            raise HomeAssistantError("Retten er ændret i mellemtiden")
        koed = [x for x in koebt if plan.er_koed(x)]
        behov = max(1, round(self.portioner(date.fromisoformat(due) if due else None)))
        rest_tekst = (f"Rester af {rest.strip()[:60]}: " + (f"rækker til ca. {portioner} af {behov} portioner – suppler med fx brød, salat eller æg."
                                                          if portioner and portioner < behov else "rækker til hele familien.")) if rest.strip() else ""
        for p in L.alle("needs_action"):
            if lager._til(p, r, navn):  # noqa: SLF001
                L.saet(p["uid"], description=lager.frigiv(p))
        R.slet([uid])
        I.slet([v["uid"] for v in I.alle("needs_action") if v.get("description") == plan.AI_VARE and v["uid"] in fjern])
        self.t["droppet"] = self.t["droppet"][-6:] + [{"dato": due, "dag": dag, "navn": navn, "description": r["description"], "forslag": forslag,
                                                         "koebt": koebt, "rest": rest_tekst, "koed": f"{', '.join(koed)} (fra {navn}, sidste dag {ud})" if koed and ud else "", "koed_til": ud}]
        await R.gem()
        await I.gem()
        await L.gem()
        await self._gem()
        return {"forslag": forslag, "rest": rest_tekst, "koed_uden_dato": bool(koed) and not ud}

    async def _svarknap(self, ev: Event) -> None:
        a = str(ev.data.get("action"))
        if a.startswith("MADPLAN_") and "FERIE" not in a and self._laas.locked():  # planen har læst svarene og nulstiller dem bagefter
            await self.besked("Madplan", "Madplanen laves lige nu, så dit svar er ikke brugt.", slags="loerdag")
            return
        if m := re.fullmatch(r"MADPLAN_(HEL|DAGE|FERIE)_(\d{4}-\d{2}-\d{2})", a):
            try:
                if m[2] <= self.i_dag().isoformat():  # panelet må vælge for en uge, der er begyndt og venter – en gammel besked må ikke
                    raise HomeAssistantError("Ugen er allerede begyndt")
                await self.vaelg_uge(date.fromisoformat(m[2]), m[1].lower())
            except HomeAssistantError as e:  # en gammel besked må ikke ændre en ny uge
                await self.besked("Madplan", f"{e}. Intet er ændret.", slags="loerdag")
            return
        if a in ("MADPLAN_SVAR", "MADPLAN_ALT_LAVET", "MADPLAN_INGEN_LAVET"):
            if not (self.t["afventer"] and not self.t["fejlet"]) and not (
                    self.i_dag().weekday() >= 5 and svar.retter_at_kvittere(self.lister["retter"].alle(), self.i_dag())):
                await self.besked("Madplan", "Svaret kom efter, at den nye madplan blev lavet. Intet er ændret.", slags="loerdag")
                return
            ventede = self.t["afventer"]  # så laves planen med det samme – for sent at spørge til ugen
            await self.behandl_svar(ev.data.get("reply_text"), a == "MADPLAN_ALT_LAVET", ingen=a == "MADPLAN_INGEN_LAVET")
            if ventede or not self.t["svar_givet"] or not await self._spoerg_uge(self.t["svar_status"]):
                await self.besked("Madplan", self.t["svar_status"], slags="loerdag")

    async def lager_paamind(self) -> None:
        """Kl. 19: påmind om optøning (1 døgn før / 2 og 1 dag før), og kryds pakker af, når deres ret er lavet."""
        pk = lager.pakker(self.lister["lager"].alle("needs_action"), self.lister["retter"].alle(), self.i_dag())
        for uid in lager.brugt(pk):
            await self.lister["lager"].ret(uid, status="completed")
        if op := lager.tag_op(pk):
            await self.besked("Tag kød op af fryseren", lager.besked(op), {"url": f"{SIDE}#lager", "clickAction": f"{SIDE}#lager"}, slags="lager")

    async def naeste_sondag(self) -> None:
        omdoeb, fjern = plan.naeste_sondag(self.lister["retter"].alle(), self.i_dag())
        for uid, navn in omdoeb:
            await self.lister["retter"].ret(uid, summary=navn)
        if omdoeb and fjern:
            await self.lister["retter"].fjern(fjern)

    # ---------- basisvarer ("forventes hjemme" – ikke et lager med mængder) ----------
    def _basis_varer(self, bid: str) -> list[dict]:
        """Indkøbsvarerne, der hører til basisvaren (beskrivelsen BASIS:<id> er den stabile forbindelse)."""
        return [p for p in self.lister["indkob"].punkter if p.get("description") == basis.MAERKE + bid]

    @callback
    def _basis_koebt(self) -> None:
        """Krydses varens indkøbsvare af, er den fyldt op igen. At varen slettes fra listen, betyder ikke, at den er købt – undtagen
        en fast vare, som rytmen selv satte på: slettet = "vi har stadig", så den udskydes en rytme (ellers kom den aldrig igen)."""
        aendret, i_dag = False, self.i_dag().isoformat()
        for b in (self.t.get("basis") or []) + self.t["faste"]:
            varer = self._basis_varer(b["id"])
            if b["status"] == basis.MANGLER and (any(p["status"] == "completed" for p in varer) or (b.get("auto") and not varer)):
                b["status"], aendret = basis.HJEMME, True
                if "uger" in b:
                    b["sidst"], b["auto"] = i_dag, False
        if aendret:
            self._opgave(self._gem())

    async def faste_rytme(self) -> list[str]:
        """Søndag: faste varer, der efter deres rytme slipper op i den kommende uge, kommer på listen. Ikke på ferie. → navnene."""
        if self._fri():
            return []
        grænse, ud = (self.i_dag() + timedelta(days=7)).isoformat(), []
        for b in self.t["faste"]:
            if b.get("uger") and b["status"] == basis.HJEMME and \
                    (date.fromisoformat(b.get("sidst") or self.i_dag().isoformat()) + timedelta(weeks=b["uger"])).isoformat() < grænse:  # slipper op før næste søndag (købt i dag = ikke igen)
                await self.basisvare("tom", b["id"], liste="faste")
                b["auto"] = True
                ud.append(b["navn"])
        if ud:
            await self._gem()
        return ud

    async def basisvare(self, handling: str, bid: str | None = None, navn: str | None = None, uid: str | None = None,
                        status: str = basis.HJEMME, liste: str = "basis", uger: int | None = None) -> None:
        """tilfoej (fra kataloget eller egen vare), omdoeb, fjern, tom ("Løbet tør"), fyldt ("Fyldt op"), fra_lager (et krydderi på lageret
        bliver en basisvare; mængden gemmes som note) og rytme (faste varer: hver N. uge, 0 = kun ved Løbet tør). liste: "basis" (aftensmaden
        regner med dem) eller "faste" (morgenmad og frokost – kun indkøb, aldrig en antagelse i opskrifterne).
        Alt tjekkes og rettes uden await imellem – to telefoner giver ikke dubletter."""
        t, I, L = self.t, self.lister["indkob"], self.lister["lager"]
        if liste == "faste" and handling == "fra_lager":
            raise HomeAssistantError("Kun basisvarer kan komme fra lageret")
        if t[liste] is None and handling not in ("tilfoej", "fra_lager"):
            raise HomeAssistantError("Vælg først en basisvare")
        if handling in ("tilfoej", "fra_lager"):
            p = next((x for x in L.punkter if x["uid"] == uid), None) if handling == "fra_lager" else None
            if handling == "fra_lager" and p is None:
                raise HomeAssistantError("Varen findes ikke på lageret")
            ny_navn = (navn or "").strip() or (vare.uden_maengde(p["summary"]) if p else "")
            if not ny_navn:
                raise HomeAssistantError("Skriv et navn")
            if any(vare.norm(b["navn"]) == vare.norm(ny_navn) for b in t[liste] or []):
                raise HomeAssistantError(f"{ny_navn} står allerede på listen")
            note = f"Fra lageret: {p['summary']}" + (f" ({p['description']})" if p.get("description") else "") if p else ""
            # første valg starter listen – først her, efter alle tjek (en fejl må ikke tømme salt/peber/olie-antagelsen)
            b = basis.ny(ny_navn, note)
            if liste == "faste":
                b |= {"uger": max(0, min(8, 1 if uger is None else int(uger))), "sidst": self.i_dag().isoformat()}
            t[liste] = (t[liste] or []) + [b]
            if p:
                L.slet([p["uid"]])
                await L.gem()
            if status == basis.MANGLER:  # tilføjet som "mangler": straks på indkøbslisten, som "Løbet tør"
                await self.basisvare("tom", b["id"], liste=liste)
                return
            await self._gem()
            return
        b = next((x for x in t[liste] or [] if x["id"] == bid), None)
        if b is None:
            raise HomeAssistantError("Basisvaren findes ikke")
        if handling == "omdoeb":
            if not (navn or "").strip():
                raise HomeAssistantError("Skriv et navn")
            b["navn"] = navn.strip()[:60]
        elif handling == "fjern":  # indkøbsvaren bliver stående – den kan være skrevet på med vilje
            t[liste] = [x for x in t[liste] if x["id"] != bid]
        elif handling == "rytme":
            if liste != "faste":
                raise HomeAssistantError("Kun faste varer har en rytme")
            b["uger"] = max(0, min(8, int(uger or 0)))
        elif handling == "tom":
            b["status"] = basis.MANGLER
            if "uger" in b:  # trykket i hånden: ikke rytmens (slettet = stadig mangler)
                b["auto"] = False
            varer = self._basis_varer(bid)
            if not any(p["status"] == "needs_action" for p in varer):
                if varer:  # købt før og stadig i kurven: på listen igen
                    I.saet(varer[0]["uid"], status="needs_action")
                else:
                    I.ny(b["navn"], basis.MAERKE + bid)
                await I.gem()
        elif handling == "fyldt":
            b["status"] = basis.HJEMME
            if "uger" in b:
                b["sidst"], b["auto"] = self.i_dag().isoformat(), False
            if aabne := [p["uid"] for p in self._basis_varer(bid) if p["status"] == "needs_action"]:
                I.slet(aabne)
                await I.gem()
        await self._gem()

    # ---------- opvasketabs (kun når en opvasker er valgt i indstillingerne) ----------
    async def _opvask(self, ev: Event) -> None:
        """En færdig vask på mindst 25 min bruger én tab; skyl og afbrudte starter tæller ikke."""
        gl, ny = ev.data.get("old_state"), ev.data.get("new_state")
        if not gl or not ny or str(gl.state).lower() not in KOERER or str(ny.state).lower() in (*KOERER, "unavailable", "unknown"):
            return
        # shortcut: en pause eller et udfald midt i vasken deler den, så den ikke tælles; tæl samlet køretid pr. program, hvis det sker tit
        if (ny.last_changed - gl.last_changed).total_seconds() < VASK_MIN_S:
            return
        self.t["tabs_sidst"] = dt_util.now().isoformat()
        if self.t["tabs"] is not None:
            self.t["tabs"] = max(0, self.t["tabs"] - 1)
        await self._gem()
        await self._tabs_tjek()

    async def _tabs_tjek(self) -> None:
        """Ved grænsen kommer 'Opvasketabs' på indkøbslisten – én gang."""
        o, n = self.opvasker, self.t["tabs"]
        if not o or n is None or n > int(o.get(OPV_GRAENSE, 10)):
            return
        if not any(p.get("description") == TABS_MAERKE or "opvasketab" in p["summary"].lower() for p in self.lister["indkob"].alle("needs_action")):
            await self.lister["indkob"].tilfoej("Opvasketabs", TABS_MAERKE)

    async def _tabs_liste(self) -> None:
        """Krydses 'Opvasketabs' af på listen (telefonen, en anden liste), lægges én pakke til pr. vare."""
        if not self.opvasker:
            return
        async with self._tabs_laas:
            koebt = [p for p in self.lister["indkob"].alle("completed") if p.get("description") == TABS_MAERKE]
            if koebt:
                await self._koeb(len(koebt) * int(self.opvasker.get(OPV_PAKKE, 40)))

    async def tabs_koebt(self, antal: int) -> None:
        """Købt N tabs (panelet spørger, hvor mange): lægges til, og varen forsvinder fra listen."""
        async with self._tabs_laas:
            await self._koeb(antal)

    async def _koeb(self, antal: int) -> None:
        if fjern := [p["uid"] for p in self.lister["indkob"].alle() if p.get("description") == TABS_MAERKE]:
            await self.lister["indkob"].fjern(fjern)
        self.t["tabs"] = (self.t["tabs"] or 0) + antal
        await self._gem()

    async def tabs_saet(self, antal: int) -> None:
        """Talt i skabet: så mange er der."""
        self.t["tabs"] = antal
        await self._gem()
        await self._tabs_tjek()

    # ---------- påmindelse i butikken ----------
    async def _butikker(self, lat: float, lon: float) -> list[dict]:
        """Dagligvarebutikkerne i området omkring punktet – hentes fra OpenStreetMap første gang og huskes en måned."""
        n = butik.flise(lat, lon)
        f = self.t["fliser"].get(n)
        if f and f.get("v") == butik.VERSION and f["dato"] >= (self.i_dag() - timedelta(days=30)).isoformat():
            return f["butikker"]
        if (fejlet := self._fejlet.get(n)) and dt_util.now() - fejlet < timedelta(minutes=10):
            return self._gemte(f)  # serveren fejlede for nylig: vent lidt i stedet for at spørge ved hver melding
        if n not in self._henter:  # telefonen melder ofte: alle meldinger venter på den samme hentning
            self._henter[n] = self.hass.async_create_task(self._hent_flise(n))
        try:
            b = await asyncio.shield(self._henter[n])
        finally:
            if self._henter.get(n) and self._henter[n].done():
                self._henter.pop(n, None)
        if b is None:
            self._fejlet[n] = dt_util.now()
            return self._gemte(f)
        self._fejlet.pop(n, None)
        return b

    def _gemte(self, f: dict | None) -> list[dict]:
        """Kan området ikke hentes: områdets gamle liste, ellers alle gemte butikker (en butik lige over kanten ligger i nabolisten)."""
        gyldige = {k: x for k, x in self.t["fliser"].items() if x.get("v") == butik.VERSION}  # gamle har tankstationer og kiosker med
        return f["butikker"] if f in gyldige.values() else [b for x in gyldige.values() for b in x["butikker"]]

    async def butikker_naer(self) -> dict:
        """Dagligvarebutikkerne omkring hjemmet (dem, påmindelsen kender her) – nærmeste først, højst 50."""
        lat, lon = self.hass.config.latitude, self.hass.config.longitude
        b = await self._butikker(lat, lon)
        ud = sorted(({"navn": x["navn"], "adresse": x["adresse"], "afstand_m": round(butik.afstand(lat, lon, x["lat"], x["lon"]))} for x in b),
                    key=lambda x: x["afstand_m"])
        return {"butikker": ud[:50], "i_alt": len(b)}

    async def _hent_flise(self, n: str) -> list[dict] | None:
        try:
            b = await butik.hent_flise(async_get_clientsession(self.hass), n)
        except Exception as e:  # noqa: BLE001 – må aldrig stoppe resten; prøves igen ved næste melding
            _LOGGER.warning("Madplan: butikkerne kunne ikke hentes: %s", e)
            return None
        if b is not None:
            self.t["fliser"][n] = {"dato": self.i_dag().isoformat(), "butikker": b, "v": butik.VERSION}
            for gl in sorted(self.t["fliser"], key=lambda x: self.t["fliser"][x]["dato"])[:-40]:  # højst 40 områder gemt
                del self.t["fliser"][gl]
            await self._gem()
        return b

    async def _position(self, ev: Event) -> None:
        ny = ev.data.get("new_state")
        p = next((x for x in self.personer() if x["person_entity"] == ev.data.get("entity_id")), None)
        if p is None or ny is None or "latitude" not in ny.attributes:
            return
        lat, lon = ny.attributes["latitude"], ny.attributes["longitude"]
        if not butik.naer_hjem(lat, lon, self.hass.config.latitude, self.hass.config.longitude, self.entry.data.get(CONF_BUTIK_KM, STANDARD_BUTIK_KM)):
            self._besoeg.pop(p["id"], None)  # på tur: ingen opslag hos OpenStreetMap og ingen beskeder
            return
        b = butik.ved_butik(await self._butikker(lat, lon), lat, lon, ny.attributes.get("gps_accuracy", 0))
        if b is None:
            self._besoeg.pop(p["id"], None)  # gået: næste besøg giver en ny besked
            return
        if self._besoeg.get(p["id"], {}).get("id") != b["id"]:
            self._besoeg[p["id"]] = {"id": b["id"], "t0": dt_util.now(), "sendt": False}

            @callback
            def senere(_nu, pid=p["id"]) -> None:  # telefonen melder måske ikke igen, mens man står stille i butikken
                self._opgave(self._butik_tjek(pid))
            self.entry.async_on_unload(async_call_later(self.hass, butik.VENT_S + 1, senere))
        await self._butik_tjek(p["id"])

    async def _butik_tjek(self, pid: str) -> None:
        """Stadig i samme butik efter 3 minutter → én besked til kun den person (ikke ved forbikørsel)."""
        v = self._besoeg.get(pid)
        p = next((x for x in self.personer() if x["id"] == pid), None)
        if not v or v["sendt"] or p is None or (dt_util.now() - v["t0"]).total_seconds() < butik.VENT_S:
            return
        s = self.hass.states.get(p["person_entity"])
        b = s and "latitude" in s.attributes and butik.ved_butik(await self._butikker(s.attributes["latitude"], s.attributes["longitude"]),
                                                                 s.attributes["latitude"], s.attributes["longitude"], s.attributes.get("gps_accuracy", 0))
        if not b or b["id"] != v["id"]:
            return
        v["sendt"] = True
        varer, ugens = [x["summary"] for x in self.lister["indkob"].alle("needs_action")], self.t["butik"]
        if (flere := self.flere_butikker()) and (her := next((n for n in sorted(flere, key=len, reverse=True) if n.lower() in b["navn"].lower()), None)):
            # flere steder: i en af ugens butikker kun det, der skal købes dér (og varer uden butik)
            varer, ugens = [vare.med_butik(v, None, flere) for v in varer if vare.butik_af(v, flere) in (None, her)], ""
        if varer:
            titel, tekst = butik.besked(varer, b, ugens)
            await self.besked(titel, tekst, {"url": f"{SIDE}#indkob", "clickAction": f"{SIDE}#indkob"}, til=[p], slags="butik")

    # ---------- vægt (kun personer på kur) ----------
    def vaegt_status(self, p: dict) -> dict:
        """Vægtplanen for en person på kur: start = vægten ved kurens start, mål = start − ønsket tab, tempo = tab ÷ uger til slutdato."""
        x, v = p["data"], self.t["vaegt"].get(p["id"], {})
        s, start, slut = float(x[P_VAEGT]), date.fromisoformat(x[P_START]), date.fromisoformat(x[P_SLUT])
        m, r = s - float(x[P_TAB]), familie.ugetab(float(x[P_TAB]), start, slut) or 0.5
        seneste = float(v.get("seneste", s))
        vejet = date.fromisoformat(v["seneste_dato"]) if v.get("seneste_dato") else self.i_dag()
        d = self.i_dag()
        return {"vaegt": seneste, "start": s, "maal": round(m, 1), "ugetab": r, "kcal": x.get(P_KCAL), "slutdato": slut.isoformat(),
                "plan_i_dag": vaegt.plan(s, m, r, start, d), "ugens_maal": vaegt.ugens_maal(s, m, r, start, d),
                "vejedag": vaegt.vejedag(d).isoformat(), "tabt": vaegt.tabt(s, seneste), "procent": vaegt.procent(s, m, seneste),
                "tilbage": vaegt.tilbage(m, seneste), "uger_tilbage": vaegt.uger_tilbage(m, r, seneste),
                "maaldato_plan": vaegt.maaldato(s, m, r, start).isoformat(), "foran": vaegt.foran(s, m, r, start, vejet, seneste),
                "siden": vaegt.siden(float(v["forrige"]), seneste) if "forrige" in v else None,
                "seneste_dato": v.get("seneste_dato"), "vejninger": v.get("log", [])[-60:]}

    async def registrer_vaegt(self, person_id: str, kg: float) -> None:
        p = next((x for x in self.personer() if x["id"] == person_id and x["kur"]), None)
        if p is None:
            raise HomeAssistantError("Personen er ikke på kur")
        d = self.i_dag().isoformat()
        v = self.t["vaegt"].setdefault(person_id, {})
        if v.get("seneste_dato") and v["seneste_dato"] < d:  # første vejning på en ny dag: den gamle bliver "forrige"
            v["forrige"], v["forrige_dato"] = v["seneste"], v["seneste_dato"]
        v.update(seneste=round(kg, 1), seneste_dato=d)
        v["log"] = [x for x in v.get("log", []) if x[0] != d] + [[d, round(kg, 1)]]
        await self._gem()
        st = self.vaegt_status(p)
        f = lambda x: f"{x:.1f}".replace(".", ",")  # noqa: E731
        if st["siden"] is None:
            linje = f"Planen er {f(st['ugetab'])} kg om ugen mod {f(st['maal'])} kg."
        else:
            retning = "Ned" if st["siden"] > 0 else ("Op" if st["siden"] < 0 else "Uændret")
            foran = (f"du er {f(st['foran'])} kg foran 💪" if st["foran"] > 0 else
                     f"du er {f(abs(st['foran']))} kg bagud" if st["foran"] < 0 else "du er præcis på planen")
            linje = f"{retning} {f(abs(st['siden']))} kg siden forrige vejning. Planen siger {f(st['plan_i_dag'])} kg i dag – {foran}."
        await self.besked(f"Vejning: {f(kg)} kg", f"{linje} Tabt i alt {f(st['tabt'])} af {f(st['start'] - st['maal'])} kg.", til=[p], slags="vaegt")

    async def _vejedag(self) -> None:
        for p in self.personer():
            if p["kur"] and self.t["vaegt"].get(p["id"], {}).get("seneste_dato") != self.i_dag().isoformat():
                st = self.vaegt_status(p)
                f = lambda x: f"{x:.1f}".replace(".", ",")  # noqa: E731
                await self.besked("Vejedag ⚖️", f"Ugens mål er {f(st['ugens_maal'])} kg. Sidst vejede du {f(st['vaegt'])} kg. "
                                  "Registrér vægten i madplanen.", {"url": f"{SIDE}#vaegt"}, til=[p], slags="vaegt")
