"""Vægtplan pr. person på kur (tvilling: skabelonerne i vaegt_maal.yaml). s = startvægt, m = mål, r = kg/uge, v = seneste vejning."""
from __future__ import annotations

from datetime import date, timedelta


def plan(s: float, m: float, r: float, start: date, dag: date) -> float:
    """Planlagt vægt på en dag: lineært fra start, aldrig under målet."""
    return round(max(m, s - r * max((dag - start).days, 0) / 7), 1)


def vejedag(dag: date) -> date:
    return dag + timedelta(days=(6 - dag.weekday()) % 7)  # søndag


def ugens_maal(s: float, m: float, r: float, start: date, dag: date) -> float:
    return plan(s, m, r, start, vejedag(dag))


def tabt(s: float, v: float) -> float:
    return round(s - v, 1)


def procent(s: float, m: float, v: float) -> float:
    i_alt = s - m
    return round(min(max((s - v) / i_alt * 100, 0), 100), 0) if i_alt > 0 else 0


def tilbage(m: float, v: float) -> float:
    return round(max(v - m, 0), 1)


def uger_tilbage(m: float, r: float, v: float) -> int:
    return int(round(max(v - m, 0) / r, 0))


def maaldato(s: float, m: float, r: float, start: date) -> date:
    return start + timedelta(days=int(round((s - m) / r * 7, 0)))


def foran(s: float, m: float, r: float, start: date, vejet: date, v: float) -> float:
    """Positiv = foran planen (vejer mindre end planen på vejedagen)."""
    return round(max(m, s - r * max((vejet - start).days, 0) / 7) - v, 1)  # uafrundet plan, så kun én afrunding


def siden(forrige: float, v: float) -> float:
    return round(forrige - v, 1)
