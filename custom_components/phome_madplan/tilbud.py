"""Ugens tilbud fra ShelfAtlas og Prej (hver husstand med sin egen gratis nøgle), REMA's egen app (uden nøgle) og – med "Benyt Tjek"
slået til, som det er ved en ny opsætning – Tjeks åbne MCP-server (eTilbudsavis, uden nøgle). Svarene omsættes til
samme form som de gamle Tjek-tilbud (heading, pricing, quantity, run_from, run_till), så panel og prompt er uændrede."""
from __future__ import annotations

import asyncio
import logging
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import aiohttp

from .uge import unik

_LOGGER = logging.getLogger(__name__)
INGEN = "(ingen tilbud fundet)"
SA, PREJ = "https://api.shelfatlas.com/api/v1/public/catalog/", "https://api.prej.app/v1/"
REMA = "https://api.digital.rema1000.dk/api/v3/"  # shortcut: REMA-appens API er udokumenteret og kan ændres uden varsel – derfor kun sidste reserve
TJEK = "https://etilbudsavis.dk/mcp"  # Tjeks åbne MCP-server (ikke deres API). Kun med "Benyt Tjek" slået til
NAVN = {"sa": "ShelfAtlas", "prej": "Prej", "rema": "REMA 1000", "tjek": "eTilbudsavis"}
FRI = {"rema"}  # kilder uden nøgle
# Kæde (gamle Tjek-id'er bevares som nøgler – de står i brugernes opsætning) → kilder i prioriteret rækkefølge (kilde, slug).
# Prej har Coop-kædernes aviser, ShelfAtlas resten; den næste er reserve, når en nøgle mangler, kilden fejler eller er tom.
KILDER = {
    "11deC": (("sa", "rema"), ("prej", "rema1000"), ("rema", "")),
    "71c90": (("sa", "lidl"), ("prej", "lidl")),
    "9ba51": (("sa", "netto"), ("prej", "netto")),
    "93f13": (("sa", "bilka"), ("prej", "bilkatogo")),  # Bilkas dagligvarer ligger under bilkatogo hos Prej
    "c1edq": (("prej", "kvickly"), ("sa", "kvickly")),
    "0b1e8": (("prej", "superbrugsen"), ("sa", "superbrugsen")),
    "d311fg": (("prej", "brugsen"),),
    "DWZE1w": (("prej", "365discount"),),
    "267e1m": (("sa", "meny"), ("prej", "meny")),
    "88ddE": (("sa", "spar"), ("prej", "spar")),
    "7Rwpw5": (("prej", "nemlig"),),
    "bdf5A": (("sa", "foetex"), ("prej", "fotex")),
    "65caN": (("sa", "loevbjerg"),),
    "603dfL": (("sa", "min-koebmand"), ("prej", "minkobmand")),
    "70d42L": (("sa", "abc-lavpris"),),
    "f6f54": (("sa", "let-koeb"),),
}
SIDER = {"sa": 5, "prej": 4, "rema": 5, "tjek": 4}  # shortcut: højst 1000/400 tilbud pr. kæde (gratis-kvoterne: 1000 kald/md og 25 kald/døgn); hæv ved betalt plan. Tjek: sider pr. afdeling
# Tjeks afdelinger: maden først, for planen får kun de første LOFT tilbud. Resten (tøj, elektronik, blomster …) hentes ikke
AFDELINGER = ("meat-and-fish", "fruits-and-vegetables", "dairy-and-cold", "colonial", "frozen", "cold-cuts", "bread-and-cakes",
              "beverages", "snacks-and-candies", "household")
LOFT = 200  # tilbud pr. butik i prompten (Bilka har ~1850 inkl. nonfood)
DK = ZoneInfo("Europe/Copenhagen")
ENHEDER = {"g": ("kg", .001), "kg": ("kg", 1), "ml": ("l", .001), "cl": ("l", .01), "dl": ("l", .1), "l": ("l", 1), "pcs": ("pcs", 1)}


def kilder(bid: str, noegler: dict) -> list[tuple[str, str]]:
    """Kædens kilder (kilde, slug) i prioriteret rækkefølge, som familien har nøgle til (eller der ikke kræver nøgle).
    Tjek først, når familien selv har slået det til – kædens nøgle (bid) er Tjeks id."""
    tjek = [("tjek", bid)] if noegler.get("tjek") and bid in KILDER else []
    return tjek + [(k, slug) for k, slug in KILDER.get(bid, ()) if k in FRI or noegler.get(k)]


def _tilbud(navn, pris: float, fra: str, til: str, maengde=None, enhed=None, stk=1) -> dict:
    """Ét tilbud i den fælles form. til er sidste dag (inklusive). Danske dage uden tidszone – panelet læser dem som lokal tid."""
    q = {}
    if maengde and enhed in ENHEDER:
        si, f = ENHEDER[enhed]
        q = {"size": {"from": maengde, "to": maengde}, "unit": {"symbol": enhed, "si": {"symbol": si, "factor": f}}, "pieces": {"from": stk}}
    pris = round(pris, 2)
    return {"heading": " ".join(str(navn).split())[:120], "pricing": {"price": pris if pris % 1 else int(pris)}, "quantity": q,
            "run_from": f"{fra}T00:00:00", "run_till": f"{til}T23:59:59"}


def _dk_dag(s) -> str:
    """ShelfAtlas' tidspunkt (dansk midnat i UTC, fx '2026-11-06T23:00:00.000Z' = 7/11) → dansk dato."""
    t = datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    return (t.astimezone(DK) if t.tzinfo else t).date().isoformat()


def _efter_enhedspris(pris: float, up: float, enhed) -> tuple:
    """Pakningens størrelse ud fra pris ÷ enhedspris (kg/l/stk) → (mængde, enhed); (None, None) uden enhedspris."""
    if up > 0 and enhed in ("kg", "l"):
        st = pris / up
        return (round(st * 1000), "g" if enhed == "kg" else "ml") if st < 1 else (int(m) if (m := round(st, 2)) % 1 == 0 else m, enhed)
    if up > 0 and enhed == "stk":
        return round(pris / up), "pcs"
    return None, None


def fra_shelfatlas(o: dict) -> dict | None:
    """ShelfAtlas-tilbud → fælles form. Kun kampagnepriser; størrelsen fra ml/stk eller pris ÷ enhedspris."""
    try:
        pris, fra, til = float(o["price"]), _dk_dag(o["validFrom"]), _dk_dag(o["validTo"])
    except (KeyError, TypeError, ValueError, OverflowError):
        return None
    if not o.get("rawName") or o.get("priceKind", "campaign") != "campaign" or pris <= 0:
        return None
    try:
        up = float(o.get("unitPrice") or 0)
    except (TypeError, ValueError):
        up = 0
    if o.get("volumeMl"):
        mg, en, stk = o["volumeMl"], "ml", o.get("unitCount") or 1
    else:
        (mg, en), stk = _efter_enhedspris(pris, up, o.get("unitPriceUnit")), 1
    return _tilbud(o["rawName"], pris, fra, til, mg, en, stk)


def fra_prej(o: dict, i_dag: date) -> dict | None:
    """Prej-tilbud → fælles form. Priser i øre; uden startdato gælder tilbuddet fra i dag (REMA dater kun slutningen)."""
    try:
        pris, til = int(o["price"]) / 100, str(o["offer_ends"])[:10]
        fra = str(o.get("offer_starts") or i_dag.isoformat())[:10]
        date.fromisoformat(fra), date.fromisoformat(til)
    except (KeyError, TypeError, ValueError):
        return None
    if not o.get("name") or pris <= 0:
        return None
    en = {"stk": "pcs"}.get(o.get("unit"), o.get("unit"))
    navn, maerke = str(o["name"]), str(o.get("brand") or "")
    navn = navn if not maerke or navn.lower().startswith(maerke.lower()) else f"{maerke} {navn}"  # navnet har ofte mærket i forvejen
    return _tilbud(navn, pris, fra, til, o.get("quantity"), en)


def fra_tjek(o: dict) -> dict | None:
    """Tjek-tilbud → fælles form. Kun avisvarer (ikke fast sortiment) med en pris, alle kan få – "fra"-, app- og medlemspriser har
    ingen price. Tiderne er dansk midnat i UTC ('2026-12-13T23:00:00+0000' = 14/12); størrelsen er pris ÷ enhedspris."""
    try:
        pris, fra, til = float(o["price"]), _dk_dag(o["validFrom"]), _dk_dag(o["validUntil"])
        up = float(o.get("unitPrice") or 0)
    except (KeyError, TypeError, ValueError, OverflowError):
        return None
    if not o.get("name") or o.get("source") != "publication" or pris <= 0:
        return None
    return _tilbud(o["name"], pris, fra, til, *_efter_enhedspris(pris, up, {"kilogram": "kg", "liter": "l", "piece": "stk"}.get(o.get("baseUnit"))))


def _tjek_kald(bid: str, sted: dict, afdeling: str, side: int) -> dict:
    """MCP-kaldet (JSON-RPC) efter en side af en afdelings tilbud. sted: {latitude, longitude} – uden sted svarer serveren for København."""
    # shortcut: kaldes uden MCP's initialize, som serveren ikke kræver (17/12-2026); brug et MCP-bibliotek, hvis den begynder på det
    return {"jsonrpc": "2.0", "id": side, "method": "tools/call", "params": {"name": "offers_search", "arguments": {
        "businessIds": [bid], "department": afdeling, "coordinates": sted, "limit": 100, "offset": (side - 1) * 100}}}


def _tjek_raekker(svar) -> list | None:
    """Tilbuddene i MCP-svaret. None ved fejl – den kommer som HTTP 200 med error eller isError."""
    try:
        return svar["result"]["structuredContent"]["queries"][0]["offers"]
    except (KeyError, IndexError, TypeError):
        _LOGGER.warning("Madplan: tilbud fra eTilbudsavis kunne ikke læses: %s", str(svar)[:200])
        return None


def fra_rema(o: dict) -> dict | None:
    """REMA-vare → fælles form, hvis den har en kampagnepris (avisvare). Datoerne er danske dage, slutdagen inklusive."""
    x = next((x for x in o.get("prices") or () if isinstance(x, dict) and x.get("is_campaign")), None)
    try:
        pris, fra, til = float(x["price"]), str(x["starting_at"])[:10], str(x["ending_at"])[:10]
        date.fromisoformat(fra), date.fromisoformat(til)
        up = float(x.get("compare_unit_price") or 0)
    except (KeyError, TypeError, ValueError):
        return None
    if not o.get("name") or pris <= 0:
        return None
    return _tilbud(str(o["name"]).capitalize(), pris, fra, til, *_efter_enhedspris(pris, up, {"ltr": "l"}.get(x.get("compare_unit"), x.get("compare_unit"))))


async def _hent(kald, k: str, slug: str):
    """Svaret på et kald som JSON. None ved fejl (nøgle afvist, kvote brugt, netværk)."""
    try:
        async with asyncio.timeout(30):
            r = await kald
            if r.status != 200:
                _LOGGER.warning("Madplan: tilbud fra %s (%s) fejlede: HTTP %s", NAVN[k], slug, r.status)
                return None
            return await r.json()
    except (TimeoutError, aiohttp.ClientError, ValueError) as e:
        _LOGGER.warning("Madplan: tilbud fra %s (%s) fejlede: %s", NAVN[k], slug, e)
        return None


async def _hent_tjek(session, bid: str, sted: dict) -> list[dict] | None:
    """Kædens tilbud fra Tjek, afdeling for afdeling. Som hent_kaede: None ved fejl først, det hentede ved fejl midt i."""
    ud: list[dict] = []
    for afdeling in AFDELINGER:
        for side in range(1, SIDER["tjek"] + 1):
            svar = await _hent(session.post(TJEK, json=_tjek_kald(bid, sted, afdeling, side), headers={"Accept": "application/json, text/event-stream"}), "tjek", bid)
            raekker = None if svar is None else _tjek_raekker(svar)
            if not isinstance(raekker, list):
                return ud or None
            raekker = [o for o in raekker if isinstance(o, dict)]
            ud += [t for o in raekker if (t := fra_tjek(o))]
            if len(raekker) < 100 or raekker[-1].get("source") != "publication":
                break  # avisvarerne kommer først – resten er butikkens faste sortiment
    return ud


async def hent_kaede(session, k: str, slug: str, noegle, i_dag: date) -> list[dict] | None:
    """Kædens tilbud fra én kilde (for Tjek er noegle stedet). None ved fejl – så prøves næste kilde eller gårsdagens beholdes."""
    if k == "tjek":
        return await _hent_tjek(session, slug, noegle)
    ud: list[dict] = []
    cursor = None
    for side in range(1, SIDER[k] + 1):
        url = (f"{SA}offers?chain_slug={slug}&limit=200" + (f"&cursor={cursor}" if cursor else "") if k == "sa"
               else f"{PREJ}offers?chain={slug}&limit=100&page={side}" if k == "prej"
               else f"{REMA}products?per_page=1000&page={side}")
        svar = await _hent(session.get(url, headers={"Authorization": f"Bearer {noegle}"} if noegle else {}), k, slug)
        raekker = svar.get("offers" if k == "prej" else "data") if isinstance(svar, dict) else None
        if not isinstance(raekker, list):
            return ud or None
        ud += [t for o in raekker if isinstance(o, dict) and (t := fra_prej(o, i_dag) if k == "prej" else fra_shelfatlas(o) if k == "sa" else fra_rema(o))]
        if k == "sa" and not (cursor := (svar.get("pagination") or {}).get("cursor")):
            break
        if k == "prej" and len(raekker) < 100:
            break
        if k == "rema" and side >= ((svar.get("meta") or {}).get("pagination") or {}).get("last_page", 0):
            break
    return ud


def plan_linjer(raa: dict[str, list], i_dag: date) -> dict[str, list[str]]:
    """Butikkernes tilbud, der gælder i planens uge (i dag…+6) og højst løber 9 dage (ugeaviser – ikke månedskampagner som
    Nettos nonfood, ligesom før med Tjek), som prompt-linjer – højst LOFT pr. butik."""
    a, b = i_dag.isoformat(), (i_dag + timedelta(days=6)).isoformat()

    def uge_(o):
        fra, til = o["run_from"][:10], o["run_till"][:10]
        return til >= a and fra <= b and (date.fromisoformat(til) - date.fromisoformat(fra)).days <= 9
    sider = [[o | {"dealer_id": bid} for o in l if uge_(o)][:LOFT] for bid, l in raa.items()]
    return linjer(sider, list(raa))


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
