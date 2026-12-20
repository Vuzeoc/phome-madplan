"""PHome Madplan – familiens madplan med AI, indkøb, lager og kur (domæne: phome_madplan)."""
from __future__ import annotations

import json
from pathlib import Path

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.storage import Store
from homeassistant.helpers.typing import ConfigType

from homeassistant.components import frontend, panel_custom
from homeassistant.components.http import StaticPathConfig

from . import stemme, tjenester
from .const import DOMAIN
from .koordinator import Madplan

HER = Path(__file__).parent
STI = f"/{DOMAIN}_static"
PANEL = "phome-madplan"

PLATFORMS = ["sensor", "todo"]
DATAFILER = ("retter", "indkob", "lager", "tilstand", "tilbud")
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    tjenester.registrer(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    mp = Madplan(hass, entry)
    await mp.start()
    entry.runtime_data = mp
    stemme.registrer(hass, mp)
    entry.async_on_unload(entry.add_update_listener(_genindlaes))  # ny/rettet person eller opsætning → genindlæs
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    await _panel(hass)
    return True


async def _panel(hass: HomeAssistant) -> None:
    """Appen som sidepanel (som Wattlas). Versionen i adressen henter den nye fil efter en opdatering."""
    if "frontend" not in hass.config.components or getattr(hass, "http", None) is None:  # (findes altid i en rigtig HA, ikke i testene)
        return
    if not hass.data.get(STI):
        await hass.http.async_register_static_paths([StaticPathConfig(STI, str(HER / "www"), cache_headers=False)])
        hass.data[STI] = True
    version = json.loads(await hass.async_add_executor_job((HER / "manifest.json").read_text, "utf-8"))["version"]
    frontend.async_remove_panel(hass, PANEL, warn_if_unknown=False)
    await panel_custom.async_register_panel(hass, frontend_url_path=PANEL, webcomponent_name="phome-madplan-panel", sidebar_title="Madplan",
                                            sidebar_icon="mdi:chef-hat", module_url=f"{STI}/phome-madplan-panel.js?v={version}", config={})


async def _genindlaes(hass: HomeAssistant, entry: ConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    async with entry.runtime_data._laas:  # noqa: SLF001 – en plan, der kører, skal skrive færdig før en ny instans læser listerne
        ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
        if ok and "frontend" in hass.config.components:
            frontend.async_remove_panel(hass, PANEL, warn_if_unknown=False)
        return ok


async def async_remove_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Slettes integrationen, slettes også dens data (lister, vægt, tilbud) – ellers lå de stadig på disken og i alle nye backupper."""
    for n in DATAFILER:
        await Store(hass, 1, f"{DOMAIN}.{n}").async_remove()
