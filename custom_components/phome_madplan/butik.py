"""Påmindelse i butikken: er en person ved en dagligvarebutik i 3 minutter, får kun den person en besked med det, der mangler.

Butikkerne kommer fra OpenStreetMap (gratis, åbent, uden nøgle): supermarkeder og købmænd fra dagligvarekæder – ikke kiosker,
tankstationer eller andre nærbutikker. Kun inden for en valgt afstand af hjemmet (standard 30 km, så ture ikke giver beskeder). De hentes område for område (ca. 10 × 10 km), første gang en telefon er i området, og huskes i en måned. Kun områdets
hjørner sendes – aldrig den præcise position. Ingen zoner, ingen YAML. Erstatter automationen 'Indkøb · påmindelse i butikken'.
"""
from __future__ import annotations

import asyncio
import logging
import math

import aiohttp

_LOGGER = logging.getLogger(__name__)
RADIUS_M = 100  # så tæt på butikkens punkt (plus telefonens unøjagtighed, højst 100 m)
VENT_S = 180  # så længe skal man være der (ikke ved forbikørsel)
MAKS_VARER = 12
FLISE = 0.1  # grader (ca. 11 × 6 km i Danmark)
KANT = 0.003  # lidt ud over områdets kant, så en butik lige på grænsen findes fra begge sider
TYPER = ("supermarket", "convenience")  # supermarked; nærbutik kun fra en dagligvarekæde (14/12: beskeder på tankstationer og i slikbutikker)
# nærbutikker, der er købmænd – resten (tankstationer, kiosker, slik) giver ingen besked
KOEBMAND = ("spar", "købmand", "kobmand", "let-køb", "brugsen", "coop", "nærkøb", "rema", "netto", "lidl", "føtex", "meny", "løvbjerg", "365", "bilka")
VERSION = 2  # gemte områder fra før en ændring i udvalget hentes igen
# hovedserveren først; reserven (data op til et halvt år gamle – fint til butikker) når den er overbelastet eller nede
OVERPASS = ("https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter")
NAVN = "PHomeMadplan (Home Assistant integration)"  # Overpass afviser almindelige programnavne (også HA's) med et fejlsvar


def afstand(a_lat: float, a_lon: float, b_lat: float, b_lon: float) -> float:
    """Meter mellem to punkter (haversine)."""
    r = 6371000
    p1, p2 = math.radians(a_lat), math.radians(b_lat)
    d = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(b_lon - a_lon) / 2) ** 2
    return 2 * r * math.asin(math.sqrt(d))


def flise(lat: float, lon: float) -> str:
    """Områdets nøgle (sydvestligt hjørne i tiendedele grader)."""
    return f"{math.floor(lat / FLISE)},{math.floor(lon / FLISE)}"


def naer_hjem(lat: float, lon: float, h_lat: float, h_lon: float, km: float) -> bool:
    """Inden for km fra hjemmet (indstillingen; 0 = overalt)."""
    return not km or afstand(lat, lon, h_lat, h_lon) <= km * 1000


def ved_butik(butikker: list[dict], lat: float, lon: float, noejagtighed: float = 0) -> dict | None:
    """Den nærmeste butik inden for RADIUS_M (+ telefonens unøjagtighed, højst 100 m) – ellers None."""
    graense = RADIUS_M + min(max(noejagtighed or 0, 0), 100)
    bedst = min(((afstand(lat, lon, b["lat"], b["lon"]), b) for b in butikker), default=(None, None), key=lambda x: x[0])
    return bedst[1] if bedst[0] is not None and bedst[0] <= graense else None


def besked(varer: list[str], b: dict, ugens: str) -> tuple[str, str]:
    """Titel og tekst som den gamle automation: højst 12 varer, og en henvisning til ugens butik, hvis man er et andet sted."""
    navn = f"{b['navn']}, {b['adresse']}" if b.get("adresse") else b["navn"]
    tekst = f"Du er i {navn}. Der mangler stadig: {', '.join(varer[:MAKS_VARER])}" + (
        f" og {len(varer) - MAKS_VARER} mere" if len(varer) > MAKS_VARER else "") + "."
    if ugens and ugens.lower() not in b["navn"].lower() and b["navn"].lower() not in ugens.lower():
        tekst += f" Ugens madplan er bygget på tilbud fra {ugens}."
    return f"Mangler at blive handlet ({len(varer)})", tekst


def laes(elementer: list) -> list[dict]:
    """OpenStreetMap-svar → butikker. Uden navn hedder den efter typen."""
    ud = []
    for e in elementer if isinstance(elementer, list) else []:
        t = e.get("tags") or {}
        lat, lon = e.get("lat", (e.get("center") or {}).get("lat")), e.get("lon", (e.get("center") or {}).get("lon"))
        if lat is None or lon is None:
            continue
        navn = t.get("name") or t.get("brand") or {"supermarket": "Supermarked"}.get(t.get("shop"), "Butik")
        if t.get("amenity") == "fuel" or t.get("shop") != "supermarket" and not any(k in f"{navn} {t.get('brand', '')}".lower() for k in KOEBMAND):
            continue
        adresse = " ".join(x for x in (t.get("addr:street"), t.get("addr:housenumber")) if x)
        ud.append({"id": f"{e.get('type', 'n')}/{e.get('id')}", "navn": navn, "adresse": adresse, "lat": float(lat), "lon": float(lon)})
    return ud


async def hent_flise(session, noegle: str) -> list[dict] | None:
    """Alle dagligvarebutikker i ét område. None ved fejl (så prøves der igen senere), [] hvis området ingen har."""
    y, x = (int(v) for v in noegle.split(","))
    s, w, n, e = y * FLISE - KANT, x * FLISE - KANT, (y + 1) * FLISE + KANT, (x + 1) * FLISE + KANT
    q = f'[out:json][timeout:25];nwr["shop"~"^({"|".join(TYPER)})$"]({s:.4f},{w:.4f},{n:.4f},{e:.4f});out center tags;'
    grunde = []
    for url in OVERPASS:
        try:
            async with asyncio.timeout(40):
                r = await session.post(url, data={"data": q}, headers={"User-Agent": NAVN})
                svar = await r.json(content_type=None) if r.status == 200 else None
        except (TimeoutError, aiohttp.ClientError, ValueError) as fejl:
            grunde.append(f"{url.split('/')[2]}: {type(fejl).__name__} {fejl}".strip())
            continue
        if isinstance(svar, dict) and isinstance(svar.get("elements"), list) and not svar.get("error") and not svar.get("remark"):
            return laes(svar["elements"])
        # fejl, afvisning eller afbrudt søgning (remark) – må ikke gemmes som "ingen butikker" i en måned
        grunde.append(f"{url.split('/')[2]}: " + (str(svar.get("error") or svar.get("remark") or "uventet svar") if isinstance(svar, dict)
                                                   else f"HTTP {r.status}"))
    _LOGGER.warning("OpenStreetMap: butikkerne i område %s kunne ikke hentes (%s)", noegle, "; ".join(grunde))
    return None
