"""Dagens og morgendagens ret – til sensorerne "I aften"/"I morgen" og til Assist ("hvad skal vi have i aften?").

Sætningerne virker i HA's egen Assist uden AI (også Voice PE og telefonen). Med en AI-assistent (Gemini, OpenAI …) kan den i stedet
læse sensorerne. JARVIS og andre bruger de samme sensorer og lister – intet her er JARVIS-specifikt.
"""
from __future__ import annotations

import logging
import re
from datetime import date, timedelta

_LOGGER = logging.getLogger(__name__)
AFTEN = ["hvad skal vi (have|spise) [til aftensmad] i aften", "hvad er der til aftensmad [i aften]", "hvad skal vi have til aftensmad"]
MORGEN = ["hvad skal vi (have|spise) [til aftensmad] i morgen", "hvad er der til aftensmad i morgen"]


def ret_paa(retter: list[dict], dato: date) -> dict | None:
    """Retten med datoen (den gamle 'Søndag' og 'Næste søndag' har hver sin dato, så de blandes ikke)."""
    r = next((x for x in retter if (x.get("due") or "")[:10] == dato.isoformat()), None)
    if r is None:
        return None
    tid = re.search(r"SAMLET TID:\s*([^\n]+)", r.get("description") or "")
    return {"navn": r["summary"].split(" - ", 1)[-1].strip(), "dato": dato.isoformat(), "tid": tid.group(1).strip(" .") if tid else None,
            "lavet": r["status"] == "completed", "uid": r["uid"]}


def svar(ret: dict | None, hvornaar: str) -> str:
    if ret is None:
        return f"Der er ingen ret på madplanen {hvornaar}."
    tid = f" Den tager {ret['tid']}." if ret["tid"] else ""
    return f"{hvornaar.capitalize()} skal I have {ret['navn']}.{tid}" + (" Den er allerede lavet." if ret["lavet"] else "")


def registrer(hass, mp) -> None:
    """Assist-sætningerne. Bruger HA's sætnings-udløsere (samme som automationernes); findes de ikke, springes de over."""
    if mp.skygge:  # prøvetilstand: den gamle madplan svarer stadig på "hvad skal vi have i aften"
        _LOGGER.info("PHome Madplan: prøvetilstand – Assist-sætningerne er slået fra")
        return
    try:
        from homeassistant.components.conversation.agent_manager import get_agent_manager  # noqa: PLC0415
        am = get_agent_manager(hass)
    except (ImportError, KeyError, AttributeError) as e:
        _LOGGER.info("PHome Madplan: Assist-sætninger er ikke tilgængelige (%s) – sensorerne virker stadig", e)
        return
    for saetninger, dage, hvornaar in ((AFTEN, 0, "i aften"), (MORGEN, 1, "i morgen")):
        async def cb(_input, _result, dage=dage, hvornaar=hvornaar) -> str:
            return svar(ret_paa(mp.lister["retter"].alle(), mp.i_dag() + timedelta(days=dage)), hvornaar)
        mp.entry.async_on_unload(am.register_trigger(saetninger, cb))
