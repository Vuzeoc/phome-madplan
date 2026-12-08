"""Appens tre lister som HA-todo-entiteter: todo.phome_madplan, todo.phome_indkobsliste, todo.phome_lager."""
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .lister import ListeEntitet


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, add: AddConfigEntryEntitiesCallback) -> None:
    add([ListeEntitet(entry.entry_id, l) for l in entry.runtime_data.lister.values()])
