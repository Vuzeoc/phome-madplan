"""Ugen er mandag–søndag; planen laves søndag for den kommende mandag (tvilling: custom_templates/madplan.jinja + ugeplanens uge_start)."""
from __future__ import annotations

from datetime import date, timedelta

NOEGLER = ("mandag", "tirsdag", "onsdag", "torsdag", "fredag", "lordag", "sondag")  # AI-strukturens felter
NAVNE = ("Mandag", "Tirsdag", "Onsdag", "Torsdag", "Fredag", "Lørdag", "Søndag")


def kant(d: date) -> date:
    """Kommende søndag, eller i dag hvis det er søndag. Retter med dato før kant skal være kvitteret."""
    return d + timedelta(days=(6 - d.weekday()) % 7)


def uge_start(d: date) -> date:
    """Planens mandag: i morgen, hvis det er søndag, ellers denne uges mandag."""
    return d + timedelta(days=1 if d.weekday() == 6 else -d.weekday())


def unik(xs: list) -> list:
    """Jinjas unique: første forekomst bevares, og store/små bogstaver tæller som ens."""
    set_, ud = set(), []
    for x in xs:
        k = x.lower() if isinstance(x, str) else x
        if k not in set_:
            set_.add(k)
            ud.append(x)
    return ud


def trunc90(s: str) -> str:
    """Jinjas truncate(90, true, '') med HA's leeway 5: kun navne over 95 tegn klippes – og så til 90."""
    return s if len(s) <= 95 else s[:90]
