"""Ugeplanens prompt (tvilling: madplan_prompt i ugeplanen). Familie, butikker og portioner kommer fra opsætningen; resten er ordret."""
from __future__ import annotations

from datetime import date, timedelta

from . import prompt_tekst as T
from .plan import AI_RET, ingredienser
from .uge import NAVNE, NOEGLER, kant

INGEN = "(ingen tilbud fundet)"


def _og(navne: list[str]) -> str:
    return navne[0] if len(navne) == 1 else ", ".join(navne[:-1]) + " og " + navne[-1]


def _gen(navn: str) -> str:
    """Ejefald: Annas, Lars'."""
    return navn + ("'" if navn[-1:].lower() in "sxz" else "s")


def _tal(x: float) -> str:
    return f"{x:.2f}".rstrip("0").rstrip(".").replace(".", ",")


def familie_tekst(personer: list[dict]) -> str:
    """personer: navn, alder, kur, kcal, koen. Kun fornavn og alder sendes (aldrig fødselsdato, vægt eller højde)."""
    linjer = [f"FAMILIEN: {len(personer)} personer – {_og([p['navn'] for p in personer])}."]
    for p in personer:
        if p["alder"] >= 18:
            linjer.append(f"{p['navn']}: {p.get('koen') or 'voksen'} på {p['alder']} år, på kur." if p.get("kur")
                          else f"{p['navn']}: voksen, almindelig sund kost uden kalorierestriktion.")
        elif p["alder"] >= 2:
            linjer.append(f"{p['navn']}: {p['alder']} år. Almindelig børneportion.")
        else:
            linjer.append(f"{p['navn']}: {p['alder']} år. Spiser det samme som resten, bare en mindre portion.")
    kur = [p for p in personer if p.get("kur")]
    for p in kur:
        lo, hi = round(p["kcal"] * 0.285 / 50) * 50, round(p["kcal"] * 0.34 / 50) * 50  # 1750 kcal → 500-600 som før
        linjer += [f"{_gen(p['navn'])} samlede daglige kaloriemål er cirka {p['kcal']} kcal.",
                   f"{_gen(p['navn'])} aftensmad bør indeholde cirka {lo}-{hi} kcal og 35-50 g protein."]
    if kur and len(kur) < len(personer):
        linjer.append("Resten af familien spiser almindelig sund og varieret kost.")
    boern = [p["navn"] for p in personer if p["alder"] < 18]
    if boern:
        linjer.append(f"{_og(boern)} må IKKE sættes på slankekur.")
    linjer.append("Alle skal kunne spise samme hovedret. Tilpas portionsstørrelser og tilbehør, så der ikke skal laves forskellige retter.")
    return "\n".join(linjer) + "\n"


def butik_tekst(butikker: list[str]) -> str:
    if len(butikker) == 1:
        start = (f"INDKØB OG TILBUD: Familien handler i {butikker[0]}.\n"
                 "Nedenfor står ugens tilbudsavis (vare · pris · mængde · gyldighed).\n"
                 "Byg retterne omkring tilbuddene, og brug kun varer, der normalt findes i butikken.\n")
        slut = "Står der ingen tilbud, så byg retterne af almindelige varer fra butikken.\n"
    else:
        hvilke = f"enten {butikker[0]} eller {butikker[1]}, aldrig begge" if len(butikker) == 2 else f"en af {_og(butikker).replace(' og ', ' eller ')}, aldrig flere"
        start = (f"INDKØB OG TILBUD: Familien handler kun i ÉN butik om ugen – {hvilke}.\n"
                 f"Nedenfor står ugens tilbudsaviser fra {'begge butikker' if len(butikker) == 2 else 'butikkerne'} (vare · pris · mængde · gyldighed).\n"
                 "Vælg den butik, hvor tilbuddene giver den bedste og billigste madplan for hele ugen, især på kød, kylling, fisk og grønt.\n"
                 "Byg retterne omkring tilbuddene i den valgte butik, og brug kun varer, der normalt findes i den butik.\n")
        slut = "Står der ingen tilbud, så vælg den butik, der passer bedst til retterne.\n"
    return (start + "Starter et tilbud først senere i ugen, så læg retten med den vare på en dag, hvor tilbuddet gælder.\n"
            "Skriv (tilbud) efter de ingredienser og indkøbsvarer, der er på tilbud.\nIgnorer tilbud på varer, der ikke er mad.\n" + slut)


def maengder(personer: list[dict], portioner: float) -> str:
    voksne = sum(1 for p in personer if p["alder"] >= 18)
    boern = [p for p in personer if p["alder"] < 18 and p.get("portion", 1) > 0]
    hvem = ([f"{voksne} voksne" if voksne != 1 else "1 voksen"] if voksne else []) + [f"en {p['alder']}-årig" for p in boern]
    return (f"MÆNGDER: Lav mad til {_og(hvem)} – det svarer til ca. {_tal(portioner)} voksenportioner, ikke {voksne + len(boern)}. "
            "Regn mængderne stramt, så der ikke bliver for meget mad til overs.")


def min_portion(personer: list[dict]) -> str:
    kur = [p["navn"] for p in personer if p.get("kur")]
    regel = ("Angiv præcise mængder af alle dele, herunder sauce, olie og tilbehør. Angiv rå eller tilberedt vægt. Beregn estimerede "
             "kalorier og protein. Er retten blandet sammen (wok, gryderet, fad, pasta med sauce), så angiv kun den samlede vægt af den "
             'færdige ret, fx "450 g færdig wok". Forklar ikke, hvordan man vejer.')
    if not kur:
        return ""
    if len(kur) == 1:
        return f"MIN PORTION: {regel}\n"
    return f'MIN PORTION: Én portion for hver person på kur ({_og(kur)}), fx "{kur[0]}: …; {kur[1]}: …". {regel}\n'


def basis_linje(basisvarer: list[str] | None, kort: bool = False) -> str:
    """Basisvarerne til AI'en. None = den gamle faste tekst om salt, peber og olie."""
    if basisvarer is None:
        return "Salt, peber og olie er altid hjemme." if kort else \
            "Salt, peber og olie har familien altid – læg dem kun på indkøbslisten, hvis der skal bruges noget særligt."
    from .basis import tekst  # noqa: PLC0415
    return tekst(basisvarer)


def ugeplan(*, uge_start: date, i_dag: date, personer: list[dict], portioner: float, butikker: list[str],
            tilbud: dict[str, list[str]], madplan: list[dict], indkob: list[dict], hjemme_linjer: str, rester: str,
            pakker: list[dict], tidligere_uger: list[str], favoritter: str = "", dage: tuple[str, ...] = NOEGLER,
            basisvarer: list[str] | None = None, ekstra: str = "") -> str:
    """personer: navn, alder, kur, kcal, koen, portion. tilbud: butiksnavn → linjer. Lister i todo.get_items-form."""
    k, d = kant(i_dag).isoformat(), i_dag.isoformat()
    kur = [p["navn"] for p in personer if p.get("kur")]
    ikke_kur = [p["navn"] + (f" ({p['alder']} år)" if p["alder"] < 18 else "") for p in personer if not p.get("kur")]
    dele = [T.T_START, uge_start.isoformat(), ".\nPLANENS DAGE: ",
            ", ".join(f"{n} {uge_start + timedelta(days=i):%d/%m}" for i, n in enumerate(
                ("MANDAG", "TIRSDAG", "ONSDAG", "TORSDAG", "FREDAG", "LØRDAG", "SØNDAG")) if NOEGLER[i] in dage),
            "" if len(dage) == 7 else (f".\nPLANEN STARTER MIDT I UGEN: Dagene før {NAVNE[NOEGLER.index(dage[0])].lower()} er gået. Lav KUN "
                                       f"aftensmad til de {len(dage)} dage ovenfor, og læg kun varer til dem på indkøbslisten. Familien handler i dag – ikke søndagen før planens mandag. Hvor der "
                                       f"nedenfor står syv retter, hele ugen eller et antal pakker om ugen, gælder det kun disse {len(dage)} dage"),
            T.T_DAGE, familie_tekst(personer), butik_tekst(butikker), T.T_RESTER]
    for r in madplan:
        if (r.get("description") or "").startswith(AI_RET) and (r.get("due") or "") <= k:
            st = "lavet" if r["status"] == "completed" else ("spises i aften – ikke en rest, ryk den ikke" if r.get("due") == d else "IKKE lavet")
            dele.append(f"- {r['summary']} [{r.get('due', '')}] ({st}): {ingredienser(r['description']).strip()[:300]}\n")
    dele.append("Sidste uges indkøbsliste: ")
    dele += [f"{v['summary']}{' (købt)' if v['status'] == 'completed' else ' (ikke afkrydset)'}; " for v in indkob]
    dele += [T.T_HJEMME, hjemme_linjer, T.T_REGLER]
    if rester.strip() not in ("", "unknown", "unavailable"):
        dele.append(f"Familien har selv skrevet, at dette er hjemme, og det er sikkert: {rester.strip()}\n")
    if pakker:
        dele.append(T.T_LAGER.lstrip())
        dele += [f"[{i}] {p['summary']} ({(p.get('description') or '').split(chr(10))[0].lower()})\n" for i, p in enumerate(pakker, 1)]
        dele.append(T.T_LAGER_REGLER.lstrip())
    dele.append(T.T_MAENGDER.lstrip().format(maengder=maengder(personer, portioner), basis=basis_linje(basisvarer),
                                              frokost=f"{_gen(kur[0])} frokost" if kur else "frokost"))
    dele.append("\n".join(f"{b.upper()} TILBUD:\n{chr(10).join(tilbud.get(b) or []) or INGEN}" for b in butikker))
    dele += [T.T_EFTER_TILBUD, "; ".join(tidligere_uger) if tidligere_uger else "ingen gemt endnu",
             T.T_FORMAT.format(min_portion=min_portion(personer), andre=_og(ikke_kur) if ikke_kur else "hele familien",
                               favoritter=f"FAMILIENS FAVORITTER: {favoritter.strip()}\n" if favoritter.strip() else "")]
    if ekstra.strip():
        dele.append("\n\n" + ekstra.strip())
    return "".join(dele).strip()


SMAG = ("SMAG: Hver ret skal smage af noget. Byg en aromatisk base (fx løg, hvidløg, ingefær eller chili), krydr i flere trin, og balancér salt, "
        "syre (citron, lime, eddike), fedt og sødme eller varme. Woks, gryderetter og saucer skal have flere smagsgivere end én – fx soja + "
        "hvidløg + chili + lime, ikke kun soja. Afslut med syre eller friske urter, hvor det passer. Brug først de smagsgivere, familien har "
        "hjemme (basisvarerne), og køb højst 2 nye smagsgivere om ugen. Retterne skal stadig være børnevenlige: noget stærkt kan stå ved siden "
        "af. Skriv alle smagsgivere i ingredienserne med mængde, og brug dem i fremgangsmåden.")
FEEDBACK = {"igen": "Vil gerne have igen (tidligst 4 uger efter, i en ny udgave)", "kedelig": "Var for kedelige – giv retter i den stil mere smag",
            "lang": "Tog for lang tid – vælg hurtigere retter i den stil", "boern": "Børnene kunne lide"}


def madpakke_tekst(personer: list[dict], hverdage: list[str], faste: list[str]) -> str:
    """Madpakkerne til AI'en: hvem, hvor mange, på hvilke hverdage – og hvad der allerede købes som faste varer."""
    hvem = [f"{p['navn']} ({p['alder']} år): {p['madpakker']} om ugen" for p in personer if p.get("madpakker")]
    return ("MADPAKKER: Lav også madpakker til " + "; ".join(hvem) + f" på disse hverdage: {', '.join(hverdage)}. Byg dem efter madpakkehånden "
            "(brød, protein, grønt, frugt og lidt ost eller fedt), og brug gerne rester fra aftensmaden dagen før (fx frikadeller eller kylling) – "
            "skriv så i aftensmadens opskrift, at der laves lidt ekstra. Varier pålæg og frugt hen over ugen, og hold det børnevenligt. "
            "Skriv madpakkerne i feltet madpakker, én linje pr. hverdag som 'Mandag: …'. Skriv i feltet madpakke_indkob KUN det ekstra, der skal "
            "købes til madpakkerne, én vare og samlet mængde pr. linje – ikke det, aftensmaden allerede køber."
            + (f" FASTE VARER, familien køber efter deres egen rytme (de er hjemme eller står allerede på indkøbslisten) – brug dem, men læg dem "
               f"IKKE på madpakke_indkob: "
               f"{', '.join(faste)}." if faste else ""))


def feedback_tekst(feedback: list[dict]) -> str:
    """Familiens feedback på tidligere retter (seneste først) til AI'en. Tom = ingen tekst."""
    linjer = []
    for k, navn in FEEDBACK.items():
        retter = list(dict.fromkeys(f["ret"] for f in reversed(feedback) if f["type"] == k))[:8]
        if retter:
            linjer.append(f"- {navn}: {', '.join(retter)}")
    return ("FAMILIENS FEEDBACK PÅ TIDLIGERE RETTER (brug det, men gentag ingen ret fra de sidste 4 uger):\n" + "\n".join(linjer)) if linjer else ""
