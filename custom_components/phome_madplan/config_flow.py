"""Opsætning: én hovedopsætning (AI, butikker, portionsjustering) + én underpost pr. person, der altid kan tilføjes, rettes og slettes."""
from __future__ import annotations

from datetime import date
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    ConfigSubentryFlow,
    OptionsFlow,
    SubentryFlowResult,
)
from homeassistant.core import callback
from homeassistant.data_entry_flow import section
from homeassistant.helpers import selector as sel
from homeassistant.util import dt as dt_util

from . import familie as F
from .uge import NOEGLER
from .const import (
    BESKEDER, BUTIKKER, CONF_AI, CONF_BUTIKKER, CONF_JUSTERING, CONF_FAVORITTER, CONF_SPISER_IKKE, CONF_ALLERGIER, CONF_MODULER, MODULER, STANDARD_MODULER, CONF_TID_HVERDAG, CONF_TID_WEEKEND, STANDARD_TID, CONF_HANDEL, CONF_SPAR_GRAENSE, STANDARD_SPAR, CONF_BUTIK_KM, STANDARD_BUTIK_KM, CONF_SHELFATLAS, CONF_PREJ, CONF_TJEK, CONF_OPVASKER, CONF_SKYGGE, DOMAIN, OPV_ENTITET, OPV_GRAENSE, OPV_PAKKE, P_AKTIVITET, P_BESKEDER, P_FOEDT, P_FRAVAER, P_FRAVAER_START, P_FRAVAER_UGER, P_KALENDER, P_KALENDER_ORD, HVEM_FELTER, P_HOEJDE, P_KCAL, P_KOEN, P_KUR, P_MADPAKKER, P_NAVN,
    P_NOTIFY, P_PERSON, P_PORTION, P_SLUT, P_START, P_TAB, P_VAEGT, SUB_PERSON,
)

KUR_FELTER = (P_VAEGT, P_HOEJDE, P_KOEN, P_AKTIVITET, P_TAB, P_SLUT, P_KCAL, P_START)


def _i_dag() -> date:
    return dt_util.now().date()


def _hoved_schema(d: dict) -> vol.Schema:
    o = d.get(CONF_OPVASKER) or {}
    return vol.Schema({
        vol.Required(CONF_AI, default=d.get(CONF_AI, vol.UNDEFINED)): sel.EntitySelector(sel.EntitySelectorConfig(domain="ai_task")),
        vol.Required(CONF_BUTIKKER, default=d.get(CONF_BUTIKKER, ["11deC", "71c90"])): sel.SelectSelector(sel.SelectSelectorConfig(
            options=[sel.SelectOptionDict(value=k, label=v) for k, v in BUTIKKER.items()], multiple=True)),
        vol.Required(CONF_HANDEL, default=d.get(CONF_HANDEL, "et")): sel.SelectSelector(sel.SelectSelectorConfig(
            options=["et", "flere"], translation_key="handel", mode=sel.SelectSelectorMode.LIST)),
        vol.Required(CONF_SPAR_GRAENSE, default=d.get(CONF_SPAR_GRAENSE, STANDARD_SPAR)): sel.NumberSelector(sel.NumberSelectorConfig(
            min=0, max=500, step=5, unit_of_measurement="kr", mode=sel.NumberSelectorMode.BOX)),
        vol.Required(CONF_BUTIK_KM, default=d.get(CONF_BUTIK_KM, STANDARD_BUTIK_KM)): sel.NumberSelector(sel.NumberSelectorConfig(
            min=0, max=2000, step=5, unit_of_measurement="km", mode=sel.NumberSelectorMode.BOX)),
        **{vol.Optional(k, description={"suggested_value": d.get(k)}): sel.TextSelector(sel.TextSelectorConfig(type=sel.TextSelectorType.PASSWORD))
           for k in (CONF_SHELFATLAS, CONF_PREJ)},
        vol.Required(CONF_TJEK, default=d.get(CONF_TJEK, not d)): sel.BooleanSelector(),  # til ved ny opsætning; en gammel uden valget er fra, til familien siger ja
        vol.Required(CONF_JUSTERING, default=d.get(CONF_JUSTERING, 100)): sel.NumberSelector(sel.NumberSelectorConfig(
            min=50, max=150, step=5, unit_of_measurement="%", mode=sel.NumberSelectorMode.SLIDER)),
        vol.Optional(CONF_FAVORITTER, description={"suggested_value": d.get(CONF_FAVORITTER)}): sel.TextSelector(
            sel.TextSelectorConfig(multiline=True)),
        **{vol.Optional(k, description={"suggested_value": d.get(k)}): sel.TextSelector() for k in (CONF_SPISER_IKKE, CONF_ALLERGIER)},
        vol.Required(CONF_TID_HVERDAG, default=d.get(CONF_TID_HVERDAG, STANDARD_TID[0])): sel.NumberSelector(sel.NumberSelectorConfig(
            min=15, max=180, step=5, unit_of_measurement="min", mode=sel.NumberSelectorMode.BOX)),
        vol.Required(CONF_TID_WEEKEND, default=d.get(CONF_TID_WEEKEND, STANDARD_TID[1])): sel.NumberSelector(sel.NumberSelectorConfig(
            min=15, max=240, step=5, unit_of_measurement="min", mode=sel.NumberSelectorMode.BOX)),
        vol.Required(CONF_MODULER, default=d.get(CONF_MODULER, list(STANDARD_MODULER))): sel.SelectSelector(sel.SelectSelectorConfig(
            options=list(MODULER), multiple=True, translation_key="moduler")),
        vol.Required(CONF_SKYGGE, default=d.get(CONF_SKYGGE, True)): sel.BooleanSelector(),
        vol.Optional(CONF_OPVASKER): section(vol.Schema({
            vol.Optional(OPV_ENTITET, description={"suggested_value": o.get(OPV_ENTITET)}): sel.EntitySelector(
                sel.EntitySelectorConfig(domain=["sensor", "binary_sensor", "switch", "select"])),
            vol.Required(OPV_PAKKE, default=o.get(OPV_PAKKE, 40)): sel.NumberSelector(sel.NumberSelectorConfig(
                min=1, max=500, step=1, unit_of_measurement="stk", mode=sel.NumberSelectorMode.BOX)),
            vol.Required(OPV_GRAENSE, default=o.get(OPV_GRAENSE, 10)): sel.NumberSelector(sel.NumberSelectorConfig(
                min=0, max=200, step=1, unit_of_measurement="stk", mode=sel.NumberSelectorMode.BOX)),
        }), {"collapsed": not o.get(OPV_ENTITET)}),
    })


def _ok_hoved(d: dict) -> dict:
    return {CONF_BUTIKKER: "mindst_en"} if not d.get(CONF_BUTIKKER) else {}


class PHomeMadplanConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input: dict | None = None) -> ConfigFlowResult:
        fejl = _ok_hoved(user_input) if user_input is not None else {}
        if user_input is not None and not fejl:
            return self.async_create_entry(title="PHome Madplan", data=user_input)
        return self.async_show_form(step_id="user", data_schema=_hoved_schema(user_input or {}), errors=fejl)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return PHomeMadplanOptionsFlow()

    @classmethod
    @callback
    def async_get_supported_subentry_types(cls, config_entry: ConfigEntry) -> dict[str, type[ConfigSubentryFlow]]:
        return {SUB_PERSON: PersonFlow}


class PHomeMadplanOptionsFlow(OptionsFlow):
    """Ret AI, butikker og portionsjustering når som helst (gemmes i opsætningens data – der er kun ét sæt)."""

    async def async_step_init(self, user_input: dict | None = None) -> ConfigFlowResult:
        fejl = _ok_hoved(user_input) if user_input is not None else {}
        if user_input is not None and not fejl:
            data = {**self.config_entry.data, **user_input}
            for k in (CONF_FAVORITTER, CONF_SPISER_IKKE, CONF_ALLERGIER, CONF_SHELFATLAS, CONF_PREJ):
                if k not in user_input:
                    data.pop(k, None)  # feltet tømt = ingen favoritter/nøgle (et tomt felt sendes slet ikke)
            mp = getattr(self.config_entry, "runtime_data", None)
            if mp and any(data.get(k) != self.config_entry.data.get(k) for k in (CONF_SHELFATLAS, CONF_PREJ, CONF_TJEK)):
                mp.tilbud_cache = {}
                await mp._tilbud_store.async_save({})  # noqa: SLF001 – genindlæsningen læser cachen fra disken
            self.hass.config_entries.async_update_entry(self.config_entry, data=data)
            return self.async_create_entry(data={})
        return self.async_show_form(step_id="init", data_schema=_hoved_schema(user_input or dict(self.config_entry.data)), errors=fejl)


class PersonFlow(ConfigSubentryFlow):
    """Tilføj eller ret en person. Kur-skridtene vises kun, når 'På kur' er krydset af."""

    def __init__(self) -> None:
        self._data: dict[str, Any] = {}

    def _gammel(self) -> dict:
        return dict(self._get_reconfigure_subentry().data) if self.source == "reconfigure" else {}

    def _samme_plan(self, d: dict) -> bool:
        """Retter man kun andet end vægt, mål og slutdato, fortsætter den godkendte plan (tempoet regnes fra dens startdato)."""
        g = self._gammel()
        return bool(g.get(P_KUR) and g.get(P_START) and all(g.get(k) == d.get(k) for k in (P_VAEGT, P_TAB, P_SLUT)))

    def _hvem(self) -> bool:
        return "hvem" in self._get_entry().data.get(CONF_MODULER, STANDARD_MODULER)

    async def async_step_user(self, user_input: dict | None = None) -> SubentryFlowResult:
        return await self._person(user_input)

    async def async_step_reconfigure(self, user_input: dict | None = None) -> SubentryFlowResult:
        return await self._person(user_input)

    async def _person(self, user_input: dict | None) -> SubentryFlowResult:
        g = self._gammel()
        fejl: dict = {}
        if user_input is not None:
            user_input[P_NAVN] = user_input[P_NAVN].strip()
            foedt = F.dato_fra_tekst(user_input.get(P_FOEDT), _i_dag())
            if not user_input[P_NAVN]:
                fejl = {P_NAVN: "navn_mangler"}
            elif foedt is None:
                fejl = {P_FOEDT: "dato_ugyldig"}
            elif user_input.get(P_FRAVAER) and int(user_input.get(P_FRAVAER_UGER) or 1) > 1 and not user_input.get(P_FRAVAER_START):
                fejl = {P_FRAVAER_START: "fravaer_start"}
            else:
                user_input[P_FOEDT] = foedt.isoformat()  # gemmes som før (ÅÅÅÅ-MM-DD)
                fejl = F.valider_person(date.fromisoformat(user_input[P_FOEDT]), user_input[P_KUR], _i_dag())
            if not fejl:
                behold = KUR_FELTER + (() if self._hvem() else HVEM_FELTER)  # modulet fra: felterne er skjult, men bevares
                self._data = {k: v for k, v in g.items() if k in behold} | user_input
                if P_PORTION not in user_input:
                    self._data.pop(P_PORTION, None)  # feltet tømt = efter alder igen
                if P_MADPAKKER not in user_input:
                    self._data.pop(P_MADPAKKER, None)  # feltet tømt = ingen madpakker
                if user_input[P_KUR]:
                    return await self.async_step_kur()
                self._data = {k: v for k, v in self._data.items() if k not in KUR_FELTER}
                return self._gem()
        d = user_input or g
        notify = sorted(f"notify.{s}" for s in self.hass.services.async_services_for_domain("notify") if s.startswith("mobile_app_"))
        schema = vol.Schema({
            vol.Required(P_NAVN, default=d.get(P_NAVN, vol.UNDEFINED)): sel.TextSelector(),
            # tal-tastatur (tel): skriv fx 12032016 – Androids datovælger starter i dag, så man bladrer år for år
            vol.Required(P_FOEDT, default=F.dansk_dato(d.get(P_FOEDT)) or vol.UNDEFINED): sel.TextSelector(
                sel.TextSelectorConfig(type=sel.TextSelectorType.TEL)),
            vol.Optional(P_NOTIFY, description={"suggested_value": d.get(P_NOTIFY)}): sel.SelectSelector(
                sel.SelectSelectorConfig(options=notify, custom_value=True)),
            vol.Optional(P_PERSON, description={"suggested_value": d.get(P_PERSON)}): sel.EntitySelector(
                sel.EntitySelectorConfig(domain="person")),
            vol.Required(P_BESKEDER, default=d.get(P_BESKEDER, list(BESKEDER))): sel.SelectSelector(sel.SelectSelectorConfig(
                options=list(BESKEDER), multiple=True, translation_key="beskeder")),
            vol.Optional(P_MADPAKKER, description={"suggested_value": d.get(P_MADPAKKER)}): sel.NumberSelector(sel.NumberSelectorConfig(
                min=0, max=7, step=1, mode=sel.NumberSelectorMode.BOX)),
            vol.Optional(P_PORTION, description={"suggested_value": d.get(P_PORTION)}): sel.NumberSelector(sel.NumberSelectorConfig(
                min=0, max=2, step=0.05, mode=sel.NumberSelectorMode.BOX)),
            vol.Required(P_KUR, default=d.get(P_KUR, False)): sel.BooleanSelector(),
        } | ({
            vol.Optional(P_FRAVAER, description={"suggested_value": d.get(P_FRAVAER)}): sel.SelectSelector(sel.SelectSelectorConfig(
                options=list(NOEGLER), multiple=True, translation_key="ugedag")),
            vol.Required(P_FRAVAER_UGER, default=d.get(P_FRAVAER_UGER, 1)): sel.NumberSelector(sel.NumberSelectorConfig(
                min=1, max=4, step=1, mode=sel.NumberSelectorMode.BOX)),
            vol.Optional(P_FRAVAER_START, description={"suggested_value": d.get(P_FRAVAER_START)}): sel.DateSelector(),
            vol.Optional(P_KALENDER, description={"suggested_value": d.get(P_KALENDER)}): sel.EntitySelector(sel.EntitySelectorConfig(domain="calendar")),
            vol.Optional(P_KALENDER_ORD, description={"suggested_value": d.get(P_KALENDER_ORD)}): sel.TextSelector(),
        } if self._hvem() else {}))
        return self.async_show_form(step_id="user" if self.source == "user" else "reconfigure", data_schema=schema, errors=fejl)

    async def async_step_kur(self, user_input: dict | None = None) -> SubentryFlowResult:
        fejl: dict = {}
        if user_input is not None:
            fejl = {} if self._samme_plan(user_input) else F.valider_kur(user_input[P_TAB], date.fromisoformat(user_input[P_SLUT]), _i_dag())
            if not fejl:
                self._data |= user_input
                return await self.async_step_kcal()
        d = user_input or self._data
        schema = vol.Schema({
            vol.Required(P_VAEGT, default=d.get(P_VAEGT, vol.UNDEFINED)): sel.NumberSelector(sel.NumberSelectorConfig(
                min=40, max=250, step=0.1, unit_of_measurement="kg", mode=sel.NumberSelectorMode.BOX)),
            vol.Required(P_HOEJDE, default=d.get(P_HOEJDE, vol.UNDEFINED)): sel.NumberSelector(sel.NumberSelectorConfig(
                min=120, max=230, step=1, unit_of_measurement="cm", mode=sel.NumberSelectorMode.BOX)),
            vol.Required(P_KOEN, default=d.get(P_KOEN, vol.UNDEFINED)): sel.SelectSelector(sel.SelectSelectorConfig(
                options=["mand", "kvinde"], translation_key="koen")),
            vol.Required(P_AKTIVITET, default=d.get(P_AKTIVITET, "let")): sel.SelectSelector(sel.SelectSelectorConfig(
                options=list(F.AKTIVITET), translation_key="aktivitet")),
            vol.Required(P_TAB, default=d.get(P_TAB, vol.UNDEFINED)): sel.NumberSelector(sel.NumberSelectorConfig(
                min=0.5, max=80, step=0.5, unit_of_measurement="kg", mode=sel.NumberSelectorMode.BOX)),
            vol.Required(P_SLUT, default=d.get(P_SLUT, vol.UNDEFINED)): sel.DateSelector(),
        })
        return self.async_show_form(step_id="kur", data_schema=schema, errors=fejl)

    async def async_step_kcal(self, user_input: dict | None = None) -> SubentryFlowResult:
        d = self._data
        i_dag = _i_dag()
        aar = F.alder(date.fromisoformat(d[P_FOEDT]), i_dag)
        slut = date.fromisoformat(d[P_SLUT])
        samme = self._samme_plan(d)
        fra = date.fromisoformat(self._gammel()[P_START]) if samme else i_dag
        forslag = F.kcal_forslag(d[P_VAEGT], d[P_HOEJDE], aar, d[P_KOEN], d[P_TAB], fra, slut, d.get(P_AKTIVITET, "let"))
        fejl: dict = {}
        if user_input is not None:
            fejl = F.valider_kcal(user_input[P_KCAL], d[P_KOEN])
            if not fejl:
                self._data[P_KCAL] = int(user_input[P_KCAL])
                if not samme:
                    self._data[P_START] = i_dag.isoformat()  # ny plan: vægtplanen regnes fra i dag med den nye startvægt
                return self._gem()
        u = F.ugetab(d[P_TAB], fra, slut) or 0.0
        return self.async_show_form(
            step_id="kcal",
            data_schema=vol.Schema({vol.Required(P_KCAL, default=d.get(P_KCAL, forslag["kcal"])): sel.NumberSelector(
                sel.NumberSelectorConfig(min=800, max=5000, step=10, unit_of_measurement="kcal", mode=sel.NumberSelectorMode.BOX))}),
            errors=fejl,
            description_placeholders={
                "forslag": str(forslag["kcal"]), "forbrug": str(forslag["forbrug"]),
                "ugetab": f"{u:.2f}".replace(".", ","),
                "advarsel": "Over 1 kg om ugen er hurtigt – overvej en senere slutdato. " if u > F.ADVAR_UGETAB else "",
                "senere": f"Målet kræver mindre end gulvet – en slutdato omkring {forslag['senere_slut']:%d/%m-%Y} passer bedre. "
                if forslag["senere_slut"] else "",
            },
        )

    def _gem(self) -> SubentryFlowResult:
        titel = self._data[P_NAVN]
        if self.source == "user":
            return self.async_create_entry(title=titel, data=self._data)
        return self.async_update_and_abort(self._get_entry(), self._get_reconfigure_subentry(), title=titel, data=self._data)
