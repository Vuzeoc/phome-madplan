"""Lageret: optøningspåmindelse og afkrydsning af brugte pakker (tvilling: script.kodlager_paamind i madplan_kodlager.yaml)."""
from __future__ import annotations

import re
from datetime import date, timedelta

from .plan import BRUGES, KOED_VARE

DAGE = ("mandag", "tirsdag", "onsdag", "torsdag", "fredag", "lørdag", "søndag")


def pakker(lager: list[dict], madplan: list[dict], i_dag: date) -> list[dict]:
    """Pakker med 'Bruges dato: ret'. Retten findes ved navn i madplanen (så 'byt to dage' flytter påmindelsen med)."""
    ud = []
    for p in lager:
        if p["status"] != "needs_action":
            continue
        d = p.get("description") or ""
        m = BRUGES.findall(d)
        if not m:
            continue
        ret, due, st = m[0][1].strip(), m[0][0], ""
        rid = ret_id(p)
        for r in madplan:  # retten med id'et (følger med, når dage byttes); ældre pakker uden id: retten med navnet
            if "due" in r and (r["uid"] == rid if rid else r["summary"].split(" - ", 1)[-1].strip() == ret):
                due, st = r["due"], r["status"]
        dato = date.fromisoformat(due[:10])
        om = (dato - i_dag).days
        f = re.findall(r"Optøning (\d) døgn", d)
        doegn = int(f[0]) if "Optøning" in d and f else 0
        # 5/12: kun lavede retter bruger pakken; væk fra madplanen = som før (datoen er passeret)
        ud.append({"uid": p["uid"], "navn": p["summary"], "ret": ret, "om": om, "doegn": doegn,
                   "lavet": st == "completed" or (st == "" and om < 0), "op": 1 <= om <= doegn,
                   "dag": "i morgen" if om == 1 else DAGE[dato.weekday()]})
    return ud


def brugt(pk: list[dict]) -> list[str]:
    return [p["uid"] for p in pk if p["om"] <= 0 and p["lavet"]]


def tag_op(pk: list[dict]) -> list[dict]:
    return [p for p in pk if p["op"]]


def besked(op: list[dict]) -> str:
    dele = [f"{p['navn']} til {p['dag']}: {p['ret']}"
            + ((" (2 døgn i køleskabet" + (" – tag den op nu, hvis det ikke er gjort)" if p["om"] == 1 else ")")) if p["doegn"] == 2 else "")
            for p in op]
    return ". ".join(dele) + "."


# Lagerets steder (8/12: familien skriver selv køleskab, fryser, skab og krydderier ind). Stedet står i beskrivelsens 1. linje,
# i samme form som det gamle kødlager ("Optøning 1 døgn", "På køl, udløber 2026-12-15"), så den gamle logik virker uændret.
STEDER = ("fryser", "koel", "skab", "krydderi")


def foerste_linje(sted: str, optoening: str | None = None, udloeb: str | None = None) -> str:
    """Beskrivelsens 1. linje for en ny vare. optoening: '1', '2' (døgn) eller 'frost' (steges/bages frosne)."""
    if sted == "fryser":
        return "Steges frosne" if optoening == "frost" else f"Optøning {optoening or 1} døgn"
    if sted == "koel":
        return f"På køl, udløber {udloeb}" if udloeb else "På køl"
    return "I skabet" if sted == "skab" else "Krydderi"


def sted(p: dict) -> str:
    l1 = (p.get("description") or "").split("\n")[0]
    if l1.startswith("Krydderi"):
        return "krydderi"
    if l1.startswith("I skabet"):
        return "skab"
    if l1.startswith(("På køl", "Tøet")):
        return "koel"
    return "fryser"


def opdel(pakker_: list[dict]) -> tuple[list[dict], str]:
    """→ (pakker AI'en planlægger med: fryser og køl med udløbsdato, hjemme-tekst: resten).
    KØDLAGER-reglerne ("køb ikke kød") gælder kun, når der faktisk ligger kød; ellers er alt bare 'hjemme'."""
    plan = [p for p in pakker_ if sted(p) == "fryser" or (sted(p) == "koel" and "udløber" in (p.get("description") or ""))]
    hjemme = [p for p in pakker_ if p not in plan]
    if not any(KOED_VARE.search(p["summary"]) for p in plan):
        hjemme, plan = plan + hjemme, []
    return plan, "; ".join(p["summary"] for p in hjemme)


def taget_op(p: dict, i_dag: date) -> str:
    """Ny beskrivelse, når en vare er taget op af fryseren: på køl (ingen flere påmindelser), 'Bruges'-linjen bevares.
    Sidste dag: rettens dag, mindst i morgen og højst 2 døgn frem – optøet kød holder kun 1-2 døgn på køl (14/12: hakket kød lå i 5 dage)."""
    linjer = (p.get("description") or "").split("\n")
    b = BRUGES.findall(p.get("description") or "")
    sidst = min(max(date.fromisoformat(b[0][0]) if b else i_dag, i_dag + timedelta(days=1)), i_dag + timedelta(days=2))
    return "\n".join([f"Tøet op (taget op {i_dag:%d/%m}), udløber {sidst.isoformat()}"] + linjer[1:])


# ---------- reservationer: "Bruges dato: ret" + "Ret-id: uid" (retten, pakken er lagt til side til) ----------
RET_ID = re.compile(r"^Ret-id: (\S+)$", re.M)


def ret_id(p: dict) -> str | None:
    m = RET_ID.search(p.get("description") or "")
    return m.group(1) if m else None


def reserver(p: dict, dato: str, ret: str, uid: str | None) -> str:
    """Ny beskrivelse: pakkens egen første linje (som den er NU – fx "Tøet op") + reservationen."""
    l1 = (p.get("description") or "").split("\n")[0]
    return f"{l1}\nBruges {dato[:10]}: {ret}" + (f"\nRet-id: {uid}" if uid else "")


def frigiv(p: dict) -> str:
    return (p.get("description") or "").split("\n")[0]


def _til(p: dict, ret: dict, navn: str) -> bool:
    """Er pakken reserveret til retten? Efter id, ellers (ældre pakker) efter navn."""
    rid, b = ret_id(p), BRUGES.findall(p.get("description") or "")
    return rid == ret["uid"] if rid else bool(b) and b[0][1].strip() == navn


def flyt(lager_aabne: list[dict], ret: dict, navn: str, ny_dato: str) -> list[tuple[str, str]]:
    """Retten er flyttet til en anden dag (byt to dage): dens pakker følger med – ny dato, samme ret. → [(uid, beskrivelse)]."""
    return [(p["uid"], reserver(p, ny_dato, navn, ret["uid"])) for p in lager_aabne if _til(p, ret, navn)]


def ny_ret(lager_aabne: list[dict], gammel: dict, gammel_navn: str, ny_uid: str, ny_navn: str, dato: str, ingredienser: list[str]) -> list[tuple[str, str]]:
    """Retten er erstattet (byt ret, gæster, fortryd) af en ny ret (ny_uid). Pakker til den gamle ret beholdes, hvis den nye ret bruger
    samme vare, ellers frigives de. Frie pakker i fryser/køl, som den nye ret bruger, reserveres (én pr. ingrediens). → [(uid, beskrivelse)]."""
    from .vare import dele  # noqa: PLC0415
    brug = {dele(i)[0] for i in ingredienser} - {""}
    ud, frigivet, daekket = [], [], set()
    for p in lager_aabne:
        if _til(p, gammel, gammel_navn):
            if (n := dele(p["summary"])[0]) in brug:
                ud.append((p["uid"], reserver(p, dato, ny_navn, ny_uid)))
                daekket.add(n)
            else:
                ud.append((p["uid"], frigiv(p)))
                frigivet.append(p)
    frie = frigivet + [p for p in lager_aabne if p not in frigivet and not BRUGES.search(p.get("description") or "")
                       and sted(p) in ("fryser", "koel")]
    for p in frie:
        if (n := dele(p["summary"])[0]) in brug and n not in daekket:
            ud = [x for x in ud if x[0] != p["uid"]] + [(p["uid"], reserver(p, dato, ny_navn, ny_uid))]
            daekket.add(n)
    return ud
