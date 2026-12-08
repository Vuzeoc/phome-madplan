"""Ugens tilbudsaviser fra Tjek (eTilbudsavis' offentlige aviser – ingen konto, ingen nøgle). Tvilling: ugeplanens tilbud_kataloger + tilbud."""
from __future__ import annotations

import asyncio
import logging

import aiohttp

from .uge import unik
from datetime import date, timedelta

_LOGGER = logging.getLogger(__name__)
API = "https://squid-api.tjek.com/v2/"
INGEN = "(ingen tilbud fundet)"


def kataloger(kat, i_dag: date) -> list[str]:
    """Aviser, der gælder i dag…+6 og højst løber 9 dage (ugeaviser, ikke månedskataloger)."""
    ud = []
    for k in kat if isinstance(kat, list) else []:
        fra, til = k["run_from"][:10], k["run_till"][:10]
        if til >= i_dag.isoformat() and fra <= (i_dag + timedelta(days=6)).isoformat() and (
                date.fromisoformat(til) - date.fromisoformat(fra)).days <= 9:
            ud.append(k["id"])
    return ud


def _trunc70(s: str) -> str:
    return s if len(s) <= 75 else s[:70]  # Jinjas truncate(70, true, '') med leeway 5


def linjer(sider: list, butikker: list[str]) -> dict[str, list[str]]:
    """Tilbud → én linje pr. vare og butik: 'vare · pris kr · mængde · gælder dd/mm-dd/mm' (dubletter fjernet, rækkefølgen bevaret)."""
    ud: dict[str, list[str]] = {b: [] for b in butikker}
    for side in sider:
        for o in side if isinstance(side, list) else []:
            q = o.get("quantity") or {}
            st = q.get("size") or {}
            enhed = (q.get("unit") or {}).get("symbol", "")
            fra, til = st.get("from"), st.get("to")
            maengde = "" if not fra else f"{fra}" + (f"-{til}" if til and til != fra else "") + f" {enhed}"
            rf, rt = o["run_from"], o["run_till"]
            linje = (f"{_trunc70(o['heading'])} · {o['pricing']['price']} kr" + (f" · {maengde}" if maengde else "")
                     + f" · gælder {rf[8:10]}/{rf[5:7]}-{rt[8:10]}/{rt[5:7]}")
            if o.get("dealer_id") in ud:
                ud[o["dealer_id"]].append(linje)
    return {b: unik(l) for b, l in ud.items()}


async def hent(session, butikker: list[str], i_dag: date) -> dict[str, list[str]]:
    """Henter ugens tilbud. Fejl giver tomme lister (planen laves alligevel – som i dag)."""
    async def get(path):
        try:
            async with asyncio.timeout(30):
                r = await session.get(API + path)
                return await r.json() if r.status == 200 else None
        except (TimeoutError, aiohttp.ClientError, ValueError) as e:
            _LOGGER.warning("Tjek: %s fejlede: %s", path.split("?")[0], e)
            return None
    # shortcut: 50 aviser og 400 tilbud i alt (som YAML'en, dimensioneret til 2 butikker); hent pr. butik, hvis mange vælges
    ids = kataloger(await get(f"catalogs?dealer_ids={','.join(butikker)}&limit=50"), i_dag)
    k = ",".join(ids) if ids else "ingen"
    sider = [await get(f"offers?catalog_ids={k}&limit=100&offset={o}") for o in (0, 100, 200, 300)]
    return linjer(sider, butikker)



FELTER = ("heading", "pricing", "quantity", "run_from", "run_till")


async def raa(session, butik_id: str) -> list[dict]:
    """Ugens tilbud for én butik som rå felter – panelet matcher dem selv mod indkøbslisten (tidl. rest_command.tjek_hent i kortet)."""
    ud = []
    for o in (0, 100, 200, 300):
        try:
            async with asyncio.timeout(30):
                r = await session.get(f"{API}offers?dealer_ids={butik_id}&country_id=DK&limit=100&offset={o}")
                side = await r.json() if r.status == 200 else None
        except (TimeoutError, aiohttp.ClientError, ValueError) as e:
            _LOGGER.warning("Tjek: tilbud fejlede: %s", e)
            break
        if not isinstance(side, list) or not side:
            break
        ud += [{k: x.get(k) for k in FELTER} for x in side if isinstance(x, dict)]
    return ud
