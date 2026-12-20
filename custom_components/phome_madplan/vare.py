"""Varer: navn og mængde. Fælles for indkøbsfilteret, basisvarerne og lagerets reservationer.

Matcher kun præcise varer eller kontrollerede synonymer – aldrig et delvist ord (hvidløg er ikke løg, peberfrugt er ikke peber).
Mængder trækkes fra, når enhederne kan sammenlignes (g/kg, ml/dl/l, stk); ellers bevares varen med "tjek lager".
"""
from __future__ import annotations

import re

ENHED = {"g": ("g", 1), "gram": ("g", 1), "kg": ("g", 1000), "ml": ("ml", 1), "cl": ("ml", 10), "dl": ("ml", 100), "l": ("ml", 1000),
         "liter": ("ml", 1000), "stk": ("stk", 1)}
# tal (evt. 1,5 eller 8-12), og en enhed, der står alene (ikke "g" i "gulerod")
MAENGDE = re.compile(r"(?<![\w%,.\-])(?:(?P<gange>\d+)\s*[×x]\s*)?(?P<tal>\d+(?:[.,]\d+)?)(?:\s*-\s*\d+(?:[.,]\d+)?)?\s*(?P<enhed>kg|gram|g|ml|cl|dl|liter|l|stk|spsk|tsk|dåser|dåse|pakker|pakke|"
                     r"bundter|bundt|fed|poser|pose|glas|knivspids)?\.?(?![\wæøå%\-])", re.I)
STOERRELSE = {"stor", "store", "lille", "små", "mellemstor", "mellemstore", "ca", "ca.", "à"}
FLERTAL = {"tomater": "tomat", "gulerødder": "gulerod", "kartofler": "kartoffel", "peberfrugter": "peberfrugt", "agurker": "agurk",
           "citroner": "citron", "æbler": "æble", "pærer": "pære", "bananer": "banan", "porrer": "porre", "champignoner": "champignon",
           "squasher": "squash", "avocadoer": "avocado", "courgetter": "courgette", "appelsiner": "appelsin", "auberginer": "aubergine", "limefrugter": "lime", "rødløg": "rødløg", "æg": "æg"}
TJEK = "tjek lager"


def hel(navn: str, tekst: str) -> bool:
    """Navnet som helt ord i teksten ('løg' er ikke 'hvidløg', 'ost' ikke 'rostbøf')."""
    return bool(re.search(rf"(?<![a-zæøå]){re.escape(navn)}(?![a-zæøå])", tekst))


def norm(navn: str) -> str:
    """Varens navn til sammenligning: små bogstaver, uden mængder, parenteser, størrelsesord og flertal."""
    s = re.sub(r"\([^)]*\)", " ", str(navn).lower())
    s = MAENGDE.sub(" ", s)
    s = re.sub(r"[^a-zæøåé ]", " ", s)
    return " ".join(FLERTAL.get(w, w) for w in s.split() if w not in STOERRELSE)


def maengde(tekst: str) -> tuple[float, str] | None:
    """Første mængde i teksten i grundenhed (g, ml, stk – eller enheden selv, fx 'dåse'). Et tal uden enhed er stk."""
    m = MAENGDE.search(str(tekst))
    if not m:
        return None
    tal, enhed = float(m["tal"].replace(",", ".")) * int(m["gange"] or 1), (m["enhed"] or "stk").lower()
    enhed = {"dåser": "dåse", "pakker": "pakke", "bundter": "bundt", "poser": "pose"}.get(enhed, enhed)
    grund, faktor = ENHED.get(enhed, (enhed, 1))
    return tal * faktor, grund


def dele(linje: str) -> tuple[str, tuple[float, str] | None]:
    """'Ris - 1 kg' / 'Hakket oksekød 500 g' / '- 2 løg (Tirsdag)' → (normaliseret navn, mængde)."""
    s = re.sub(r"\([^)]*\)", " ", str(linje)).strip(" -•\t")
    if " - " in s:
        navn, rest = s.split(" - ", 1)
        return norm(navn), maengde(rest) or maengde(navn)
    return norm(s), maengde(s)


def uden_maengde(s: str) -> str:
    """'Spidskommen 50 g' → 'Spidskommen' (som brugeren skrev det, bare uden mængden)."""
    return re.sub(r"\s+", " ", MAENGDE.sub(" ", str(s))).strip(" -·")


def tekst(tal: float, grund: str) -> str:
    """Mængden pænt: 900 g, 1,5 kg, 3 dl, 4 stk."""
    def t(x: float) -> str:
        return str(int(x)) if x == int(x) else f"{round(x, 2):g}".replace(".", ",")
    if grund == "g":
        return f"{t(tal / 1000)} kg" if tal >= 1000 else f"{t(tal)} g"
    if grund == "ml":
        return f"{t(tal / 1000)} l" if tal >= 1000 else (f"{t(tal / 100)} dl" if tal >= 100 and tal % 10 == 0 else f"{t(tal)} ml")
    return f"{t(tal)} {grund}"


def butik_af(linje: str, butikker: list[str]) -> str | None:
    """Butikken i en parentes til sidst ('Kyllingebryst - 1 kg (Netto)') – kun blandt de valgte butikker."""
    for p in reversed(re.findall(r"\(([^)]*)\)", str(linje))):
        if b := next((x for x in butikker if x.lower() == p.strip().lower()), None):
            return b
    return None


def med_butik(linje: str, butik: str | None, butikker: list[str]) -> str:
    """Linjen med højst én butik, til sidst: '… (Netto)'. butik None = linjen uden butik."""
    s = re.sub(r"\s*\((?:%s)\)" % "|".join(map(re.escape, butikker)), "", str(linje), flags=re.I).strip() if butikker else str(linje)
    return f"{s} ({butik})" if butik else s


def laeg_sammen(a: str, b: str) -> str | None:
    """Samme vare to gange ('Agurk - 1 stk' + 'Agurk - 2 stk') → én linje med den samlede mængde. None = ikke samme vare/enhed."""
    (na, qa), (nb, qb) = dele(a), dele(b)
    if not na or na != nb or not qa or not qb or qa[1] != qb[1]:
        return None
    return f"{str(a).split(' - ', 1)[0].strip()} - {tekst(qa[0] + qb[0], qa[1])}"


def hjemme_poster(*tekster: str) -> list[tuple[str, tuple[float, str] | None]]:
    """Det, der er hjemme (ingredienslinjer, lagerets navne og familiens egen tekst) → (navn, mængde) pr. post."""
    ud = []
    for t in tekster:
        for p in re.split(r"[;\n]|,(?!\d)| og ", re.sub(r"\([^)]*\)", " ", str(t or ""))):
            if (n := dele(p))[0]:
                ud.append(n)
    return ud


def mangler(vare: str, hjemme: list[tuple[str, tuple[float, str] | None]]) -> str | None:
    """Indkøbsvaren efter det, der er hjemme: None = dækket. Samme vare (præcist navn), ellers urørt.
    Hjemme uden mængde = dækket (familien har selv skrevet det). Mængder, der ikke kan sammenlignes = bevares med 'tjek lager'."""
    navn, behov = dele(vare)
    ens = [m for n, m in hjemme if n == navn]
    if not navn or not ens:
        return vare
    if any(m is None for m in ens):
        return None
    if behov is None or not any(m[1] == behov[1] for m in ens):
        return vare if TJEK in vare else f"{vare} · {TJEK}"
    rest = behov[0] - sum(m[0] for m in ens if m[1] == behov[1])
    if rest <= 0:
        return None
    vis = str(vare).split(" - ", 1)[0].strip()
    return f"{vis} - {tekst(rest, behov[1])}" + (f" · {TJEK}" if any(m[1] != behov[1] for m in ens) else "")
