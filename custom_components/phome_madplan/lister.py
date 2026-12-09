"""Appens egne lister: retter, indkøb og lager. Punkterne gemmes i HA's lager (Store) i samme form, som todo.get_items giver dem
(uid, summary, status, description, due, completed), så de rene funktioner fra trin 2 kører direkte på dem."""
from __future__ import annotations

import uuid
from datetime import date, datetime

from homeassistant.components.todo import TodoItem, TodoItemStatus, TodoListEntity, TodoListEntityFeature
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import DOMAIN

LISTER = {"retter": "Madplan", "indkob": "Indkøbsliste", "lager": "Lager"}
ENTITETER = {"retter": "todo.phome_madplan", "indkob": "todo.phome_indkobsliste", "lager": "todo.phome_lager"}


class Liste:
    """Data for én liste. Al skrivning går gennem her, så koordinatoren og HA's todo-tjenester ser det samme."""

    def __init__(self, hass: HomeAssistant, noegle: str) -> None:
        self.noegle = noegle
        self._store: Store[list[dict]] = Store(hass, 1, f"{DOMAIN}.{noegle}")
        self.punkter: list[dict] = []
        self.lyttere: list = []

    async def indlaes(self) -> None:
        self.punkter = await self._store.async_load() or []

    async def _gem(self) -> None:
        await self._store.async_save(self.punkter)
        for f in self.lyttere:
            f()

    gem = _gem

    def alle(self, status: str | None = None) -> list[dict]:
        return [dict(p) for p in self.punkter if status is None or p["status"] == status]

    # Ændringer i hukommelsen (uden await): en samlet ændring tjekker og retter alt, før noget gemmes, så en anden
    # telefon eller planen aldrig ser – eller skriver ind i – en halv ændring. Gem bagefter med gem().
    def ny(self, summary: str, description: str | None = None, due: str | None = None) -> str:
        p = {"uid": str(uuid.uuid4()), "summary": summary, "status": "needs_action"}
        if description:
            p["description"] = description
        if due:
            p["due"] = due
        self.punkter.append(p)
        return p["uid"]

    def saet(self, uid: str, **felter) -> bool:
        for p in self.punkter:
            if p["uid"] == uid:
                foer = p["status"]
                for k, v in felter.items():
                    if v is not None:
                        p[k] = v
                    elif k in ("description", "due"):  # tom beskrivelse/dato = fjernet; navn og status kan ikke fjernes
                        p.pop(k, None)
                if p["status"] == "completed" and foer != "completed":
                    p["completed"] = dt_util.now().isoformat()
                elif p["status"] == "needs_action":
                    p.pop("completed", None)
                return True
        return False

    def slet(self, uids: list[str]) -> None:
        self.punkter = [p for p in self.punkter if p["uid"] not in uids]

    async def tilfoej(self, summary: str, description: str | None = None, due: str | None = None) -> str:
        uid = self.ny(summary, description, due)
        await self._gem()
        return uid

    async def ret(self, uid: str, **felter) -> None:
        self.saet(uid, **felter)
        await self._gem()

    async def fjern(self, uids: list[str]) -> None:
        self.slet(uids)
        await self._gem()

    async def flyt(self, uid: str, efter: str | None) -> None:
        p = next((x for x in self.punkter if x["uid"] == uid), None)
        if p is None or (efter is not None and not any(x["uid"] == efter for x in self.punkter)):
            raise HomeAssistantError("Punktet findes ikke på listen")
        self.punkter.remove(p)
        i = 0 if efter is None else next(n for n, x in enumerate(self.punkter) if x["uid"] == efter) + 1
        self.punkter.insert(i, p)
        await self._gem()


class ListeEntitet(TodoListEntity):
    """Listen som HA-todo (kan også ses og rettes i HA's egen todo-visning, af stemmeassistenter og i automationer)."""

    _attr_has_entity_name = False
    _attr_supported_features = (TodoListEntityFeature.CREATE_TODO_ITEM | TodoListEntityFeature.DELETE_TODO_ITEM
                                | TodoListEntityFeature.UPDATE_TODO_ITEM | TodoListEntityFeature.MOVE_TODO_ITEM
                                | TodoListEntityFeature.SET_DUE_DATE_ON_ITEM | TodoListEntityFeature.SET_DESCRIPTION_ON_ITEM)

    def __init__(self, entry_id: str, liste: Liste) -> None:
        self._l = liste
        self._attr_unique_id = f"{entry_id}_{liste.noegle}"
        self._attr_name = LISTER[liste.noegle]
        self.entity_id = ENTITETER[liste.noegle]

    async def async_added_to_hass(self) -> None:
        self._l.lyttere.append(self.async_write_ha_state)
        self.async_on_remove(lambda: self._l.lyttere.remove(self.async_write_ha_state))

    @property
    def todo_items(self) -> list[TodoItem]:
        return [TodoItem(uid=p["uid"], summary=p["summary"], status=TodoItemStatus(p["status"]), description=p.get("description"),
                         due=date.fromisoformat(p["due"][:10]) if p.get("due") else None,
                         completed=datetime.fromisoformat(p["completed"]) if p.get("completed") else None) for p in self._l.punkter]

    async def async_create_todo_item(self, item: TodoItem) -> None:
        uid = await self._l.tilfoej(item.summary or "", item.description, item.due.isoformat() if item.due else None)
        if item.status == TodoItemStatus.COMPLETED:
            await self._l.ret(uid, status="completed")

    async def async_update_todo_item(self, item: TodoItem) -> None:
        await self._l.ret(item.uid, summary=item.summary, status=str(item.status) if item.status else None,
                          description=item.description, due=item.due.isoformat() if item.due else None)

    async def async_delete_todo_items(self, uids: list[str]) -> None:
        await self._l.fjern(uids)

    async def async_move_todo_item(self, uid: str, previous_uid: str | None = None) -> None:
        await self._l.flyt(uid, previous_uid)
