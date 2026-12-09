"""Basisvarer, familien normalt har (salt, krydderier, olie). En antagelse om, at varen er hjemme – ikke et lager med mængder.

Basisvarer står stadig i opskrifterne med mængde, men kommer kun på indkøbslisten, når de er markeret "Løbet tør".
Matchningen er præcis eller via kontrollerede synonymer: sort peber er ikke peberfrugt, paprika ikke røget paprika,
olie til stegning ikke sesamolie, og tørret basilikum ikke frisk basilikum.
"""
from __future__ import annotations

import uuid

from .vare import norm

FOER = ("Salt", "Sort peber", "Olie til stegning")  # før listen er sat op: som altid (salt, peber og olie)
SYNONYMER = {
    "salt": {"salt", "groft salt", "fint salt", "havsalt", "flagesalt"},
    "sort peber": {"peber", "sort peber", "kværnet peber", "friskkværnet peber", "salt og peber"},
    "paprika": {"paprika", "sød paprika", "paprikapulver"},
    "karry": {"karry", "karrypulver"},
    "tørret oregano": {"oregano", "tørret oregano"},
    "spidskommen": {"spidskommen", "stødt spidskommen"},
    "kanel": {"kanel", "stødt kanel"},
    "chilipulver": {"chilipulver", "chili pulver"},
    "olie til stegning": {"olie", "olie til stegning", "neutral stegeolie", "rapsolie", "neutral olie", "solsikkeolie", "madolie"},
    "neutral stegeolie": {"olie", "neutral stegeolie", "olie til stegning", "rapsolie", "neutral olie", "solsikkeolie", "madolie"},
    # varianter holdes adskilt: østerssauce, fiskesauce og sojasauce er forskellige – kun almindelig "soja" er lys sojasauce
    "lys sojasauce": {"lys sojasauce", "sojasauce", "soja", "soyasauce", "soya", "lys soja"},
    "mørk sojasauce": {"mørk sojasauce", "mørk soja"},
    "sød chilisauce": {"sød chilisauce", "sweet chili sauce", "sweet chilisauce"},
    "hvidløgspulver": {"hvidløgspulver", "tørret hvidløg"},
    "stødt koriander": {"stødt koriander", "korianderfrø stødt"},
    "ingefærpulver": {"ingefærpulver", "stødt ingefær"},
    "muskatnød": {"muskatnød", "revet muskatnød", "muskat"},
    "allehånde": {"allehånde", "stødt allehånde"},
    "kardemomme": {"kardemomme", "stødt kardemomme"},
    "tomatpuré": {"tomatpuré", "tomatpure", "tomatkoncentrat"},
    "hakkede tomater": {"hakkede tomater", "hakket tomat", "flåede tomater"},
    "kokosmælk": {"kokosmælk", "kokosmaelk"},
    "hvedemel": {"hvedemel", "mel"},
    "majsstivelse": {"majsstivelse", "maizena"},
    "pankorasp": {"pankorasp", "panko"},
    "sukker": {"sukker", "alm sukker"},
}
MAERKE = "BASIS:"  # indkøbsvarens beskrivelse: BASIS:<id> – den stabile forbindelse til basisvaren
HJEMME, MANGLER = "hjemme", "mangler"


def navne(navn: str) -> set[str]:
    """Alle navne, basisvaren dækker (normaliserede)."""
    n = norm(navn)
    return SYNONYMER.get(n, set()) | {n}


def aktive(liste: list[dict] | None) -> list[str]:
    """Navnene på de basisvarer, der forventes hjemme. Ingen liste endnu = salt, peber og olie som hidtil."""
    if liste is None:
        return list(FOER)
    return [b["navn"] for b in liste if b.get("status") == HJEMME]


def daekker(aktive_navne: list[str]) -> set[str]:
    return set().union(*(navne(n) for n in aktive_navne)) if aktive_navne else set()


def ny(navn: str, note: str = "") -> dict:
    return {"id": uuid.uuid4().hex[:12], "navn": navn.strip()[:60], "status": HJEMME} | ({"note": note[:120]} if note else {})


def tekst(aktive_navne: list[str]) -> str:
    """Familiens køkken til alle AI-prompter (ugeplan, byt ret, én ret): brug det aktivt – men aldrig for enhver pris."""
    if not aktive_navne:
        return "BASISVARER: Familien har ingen faste basisvarer – alt, opskrifterne bruger, skal på indkøbslisten."
    return (f"BASISVARER (forventes hjemme): {', '.join(aktive_navne)}.\n"
            "FAMILIENS KØKKEN: Brug basisvarerne aktivt, så maden bliver mere velsmagende og relevant. Foretræk retter, der naturligt "
            "udnytter det, familien har (saucer, krydderier, pastaer, tørvarer og dåser), og kombinér dem med tilbud, lageret og varer tæt på "
            "udløb – fx kylling fra fryseren + broccoli på tilbud + østerssauce og jasminris hjemmefra. Pres aldrig en ingrediens ind i en ret "
            "bare for at bruge den. Familiens kosthensyn, ønsker, tidsramme og variation går forud. Varianter er forskellige varer: "
            "østerssauce, fiskesauce og sojasauce kan ikke bytte plads, og skriv det præcise navn (fx \"lys sojasauce\"). Skriv alle "
            "ingredienser i opskriften med mængde – også basisvarerne – og brug dem i fremgangsmåden, men læg dem IKKE på indkøbslisten. "
            "Alt andet, retten mangler (også andre krydderier og andre slags olie), skal på indkøbslisten. Lov aldrig, at en vare er fri "
            "for et allergen ud fra navnet alene – familien tjekker selv varedeklarationen.")
