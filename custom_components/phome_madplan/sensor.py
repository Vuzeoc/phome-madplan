"""sensor.phome_madplan_status (butik, afventer, svar, rester, historik) og én vægtsensor pr. person på kur."""
import copy
from datetime import timedelta

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import UnitOfMass
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers import entity_registry as er

from . import basis, stemme
from .const import DOMAIN, MODULER
from .lister import ENTITETER


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, add: AddConfigEntryEntitiesCallback) -> None:
    mp = entry.runtime_data
    add([Status(mp), Ret(mp, 0), Ret(mp, 1)] + [Vaegt(mp, p["id"], p["navn"]) for p in mp.personer() if p["kur"]]
        + ([Tabs(mp)] if mp.opvasker else []))
    reg = er.async_get(hass)
    if not mp.opvasker and (eid := reg.async_get_entity_id("sensor", DOMAIN, f"{entry.entry_id}_tabs")):
        reg.async_remove(eid)  # opvaskeren er valgt fra: ingen død sensor tilbage


class _Basis(SensorEntity):
    _attr_should_poll = False

    def __init__(self, mp) -> None:
        self.mp = mp

    async def async_added_to_hass(self) -> None:
        self.mp.lyttere.append(self.async_write_ha_state)
        self.async_on_remove(lambda: self.mp.lyttere.remove(self.async_write_ha_state))


class Status(_Basis):
    _attr_name = "Madplan status"
    _attr_icon = "mdi:chef-hat"
    # store lister: panelet får dem, men de gemmes ikke i historikken (HA's grænse er 16 KB pr. tilstand)
    _unrecorded_attributes = frozenset({"basis", "basis_daekker", "historik", "entiteter", "feedback", "faste", "madpakker", "uden_ret", "valg", "droppet", "butikker", "flere_butikker", "hvem", "ret_port"})

    def __init__(self, mp) -> None:
        super().__init__(mp)
        self._attr_unique_id = f"{mp.entry.entry_id}_status"
        self.entity_id = "sensor.phome_madplan_status"

    @property
    def native_value(self) -> str:
        return self.mp.t["butik"] or "ingen plan endnu"

    @property
    def extra_state_attributes(self) -> dict:
        t = self.mp.t
        # kopi: listerne (basisvarer, historik) ændres på stedet – samme objekt = HA ser ingen ændring, og panelet opdateres ikke
        return copy.deepcopy({k: t[k] for k in ("afventer", "fejlet", "svar_givet", "svar", "svar_status", "rester", "udloeb", "rester_gaet", "butik", "begrundelse", "historik")} | {
            "skygge": self.mp.skygge, "portioner": self.mp.portioner(), "basis": t.get("basis"),
            "moduler": [m for m in MODULER if self.mp.modul(m)], "hvem": self.mp.hvem(), "ret_port": t["ret_port"], "feedback": t["feedback"], "faste": t["faste"], "madpakker": t["madpakker"], "uden_ret": t["uden_ret"], "uge_valgt": t["uge_valgt"], "valg": t["valg"], "flere_butikker": self.mp.flere_butikker(), "butikker": self.mp.butik_navne(), "droppet": [{k: v for k, v in d.items() if k not in ("description", "koebt")} for d in t["droppet"]],
            "basis_daekker": sorted(basis.daekker(self.mp.basis_aktive())),
            "entiteter": {k: er.async_get(self.hass).async_get_entity_id("todo", DOMAIN, f"{self.mp.entry.entry_id}_{k}") or v
                          for k, v in ENTITETER.items()}} | ({
            "tabs": t["tabs"], "tabs_sidst": t["tabs_sidst"], "tabs_graense": int(o.get("graense", 10)), "tabs_pakke": int(o.get("pakke", 40)),
            } if (o := self.mp.opvasker) else {}))


class Tabs(_Basis):
    """Opvasketabs tilbage – kun når en opvasker er valgt."""
    _attr_name = "Opvasketabs"
    _attr_icon = "mdi:dishwasher"
    _attr_native_unit_of_measurement = "stk"
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, mp) -> None:
        super().__init__(mp)
        self._attr_unique_id = f"{mp.entry.entry_id}_tabs"
        self.entity_id = "sensor.phome_opvasketabs"

    @property
    def native_value(self) -> int | None:
        return self.mp.t["tabs"]

    @property
    def extra_state_attributes(self) -> dict:
        return {"sidste_vask": self.mp.t["tabs_sidst"]}


class Ret(_Basis):
    """I aften / I morgen: rettens navn som tilstand – til Assist, AI-assistenter, JARVIS, widgets og automationer."""
    _attr_icon = "mdi:silverware-fork-knife"

    def __init__(self, mp, dage: int) -> None:
        super().__init__(mp)
        self.dage = dage
        self._attr_name = "Madplan i aften" if dage == 0 else "Madplan i morgen"
        self._attr_unique_id = f"{mp.entry.entry_id}_ret_{dage}"
        self.entity_id = "sensor.phome_i_aften" if dage == 0 else "sensor.phome_i_morgen"

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        self.mp.lister["retter"].lyttere.append(self.async_write_ha_state)
        self.async_on_remove(lambda: self.mp.lister["retter"].lyttere.remove(self.async_write_ha_state))

    def _ret(self) -> dict | None:
        return stemme.ret_paa(self.mp.lister["retter"].alle(), self.mp.i_dag() + timedelta(days=self.dage))

    @property
    def native_value(self) -> str:
        r = self._ret()
        return r["navn"][:255] if r else "Ingen ret"

    @property
    def extra_state_attributes(self) -> dict:
        return self._ret() or {}


class Vaegt(_Basis):
    _attr_device_class = SensorDeviceClass.WEIGHT
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = UnitOfMass.KILOGRAMS
    _attr_suggested_display_precision = 1

    def __init__(self, mp, pid: str, navn: str) -> None:
        super().__init__(mp)
        self.pid = pid
        self._attr_name = f"Vægt {navn}"
        self._attr_unique_id = f"{mp.entry.entry_id}_vaegt_{pid}"

    def _st(self) -> dict | None:
        p = next((x for x in self.mp.personer() if x["id"] == self.pid and x["kur"]), None)
        return self.mp.vaegt_status(p) if p else None

    @property
    def available(self) -> bool:
        return self._st() is not None

    @property
    def native_value(self) -> float | None:
        st = self._st()
        return st["vaegt"] if st else None

    @property
    def extra_state_attributes(self) -> dict:
        st = self._st() or {}
        return {k: v for k, v in st.items() if k != "vaegt"} | {"person": self.pid, "navn": self._attr_name.removeprefix("Vægt ")}
