"""Ugeplanens logik i rene funktioner (tvilling: 'Struktur - Ugentlig AI-madplan og indkøb', tests/tvilling/madplan_automationer.yaml).

Elementer er dicts som todo.get_items giver dem: uid, summary, status, og description/due når de er sat.
Datoer sammenlignes som ISO-tekst, ligesom i YAML'en.
"""
from __future__ import annotations

import re
from datetime import date, timedelta

from . import basis, vare
from .const import BUTIKKER
from .uge import NAVNE, NOEGLER, kant, trunc90, unik

AI_RET, AI_VARE = "AI-MADPLAN", "AI-INDKOB"
AI_MADPAKKE = "AI-MADPAKKE"  # madpakkens varer – eget mærke, så "byt ret" ikke fjerner dem som aftensmadens
# fjerkræ og vildt med ordgrænser: "ande" må ikke ramme "mandel", "lam" ikke "lampe" (13/12: andebryst slap igennem)
VILDT = r"\band(e\w*)?\b|\bgås\w*|\blam(me\w*)?\b|\bduer?\b|kalkun|hjort|dådyr|vildt|vildsvin|kanin|fasan|perlehøne|vagtel"
KOED = re.compile("kød|kylling|okse|svine|kalkun|laks|torsk|fisk|skinke|bacon|pølse|rejer|fars|" + VILDT)
FISK = re.compile("(fisk|rødspætt|torsk|laks|kuller|sej|rødfisk|makrel|sild|ørred|pangasius|rejer|tun)")
KOED_VARE = re.compile("(?i)(kød|kylling|svine|okse|kalv|flæsk|medister|kotelet|mørbrad|schnitzel|fars|bøf|grydesteg|ribbensteg|"
                       "underlår|gullasch|nugget|skinke|bacon|pølse|" + VILDT + ")")
IKKE_KOED_VARE = re.compile("(?i)(bouillon|fond|pålæg|brød|sauce|sovs|andefedt|gåsefedt|cocktailpølse)")  # cocktailpølser er pift, ikke rettens kød


def er_koed(t: str) -> bool:
    """Kød eller fisk, der ikke holder sig: ingrediensen, rettens vare eller det, familien har skrevet. Fisk på dåse tæller ikke."""
    t = t.lower()
    return bool(KOED.search(t) or (KOED_VARE.search(t) and not IKKE_KOED_VARE.search(t)) or re.search(r"\bgris|\blever", t)
                or (any(map(FISK.match, t.split())) and not re.search("dåse|glas", t)))


BRUGES = re.compile(r"Bruges (\d{4}-\d{2}-\d{2}): ([^\n]+)")


def _d(x: dict, k: str) -> str:
    return x.get(k) or ""


def _er_ret(r: dict) -> bool:
    return _d(r, "description").startswith(AI_RET)


def ingredienser(beskrivelse: str) -> str:
    return (beskrivelse.split("INGREDIENSER:")[1] if "INGREDIENSER:" in beskrivelse else "").split("FREMGANGSMÅDE:")[0]


def ret_navn(tekst: str) -> str:
    """Første linje før FORBEREDELSESTID: (uden punktum/mellemrum i enderne)."""
    return tekst.split("FORBEREDELSESTID:")[0].split("\n")[0].strip(" .")


def sidste_uges_retter(madplan: list[dict], i_dag: date) -> list[str]:
    k, d = kant(i_dag).isoformat(), i_dag.isoformat()
    return [r["summary"].split(" - ", 1)[-1].strip() for r in madplan
            if _er_ret(r) and ((r["status"] == "completed" and _d(r, "due") < k) or _d(r, "due") == d)]


def tidligere_uger(uger: list[dict], uge_start: date, favoritter: set[str] | frozenset = frozenset()) -> list[str]:
    """Ugerne før planens uge. Familiefavoritter står kun i sidste uge (de må komme igen efter 2 uger)."""
    sidst = (uge_start - timedelta(days=7)).isoformat()
    ud = []
    for u in uger:
        if u["uge"] != uge_start.isoformat():
            r = [x for x in u["retter"] if u["uge"] >= sidst or x not in favoritter]
            if r:
                ud.append(f"{u['uge']}: {', '.join(r)}")
    return ud


def _uden_butik(summary: str) -> str:
    """'REMA 1000 Rødkål - 950 g' og 'Rødkål - 950 g (REMA 1000)' → 'Rødkål - 950 g' – opskrifterne skriver bare rødkål."""
    b = "|".join(map(re.escape, BUTIKKER.values()))
    return " ".join(re.sub(rf"\(\s*(?:{b})\s*\)|\b(?:{b})\b", " ", summary, flags=re.I).split())


def _varenavn(summary: str) -> str:
    return vare.dele(_uden_butik(summary))[0]


def _koebte_navne(indkob: list[dict]) -> list[str]:
    """Navnene på madplanens købte varer (afkrydset AI-INDKOB), sammenlignelige med ingredienserne."""
    return [n for v in indkob if v["status"] == "completed" and _d(v, "description") == AI_VARE and len(n := _varenavn(v["summary"])) >= 3]


def _fra_lager(linje: str) -> bool:
    """Ingrediensen kommer fra en pakke: '(fra lager [3])', '[3]', '(lager, på køl)' eller '(fra fryseren)'."""
    return bool(re.search(r"(?i)\bfra lager|\(lager|fra fryseren|\[\d+\]", linje))


def _ingredienslinjer(data: dict) -> list[str]:
    return [l for k in NOEGLER for l in re.split(r"\n|,(?!\d)", ingredienser(beskrivelse(str(data.get(k) or "")))) if l.strip()]


def ikke_koebt(indkob: list[dict], data: dict, varer: list[str]) -> list[str]:
    """Det, der mangler på den nye liste af madplanens varer, som aldrig blev krydset af, og som de nye retter bruger: de er ikke
    hjemme, selv om AI'en regnede med dem. Mængden er de nye retters (minus det, der allerede står på listen). Det, familien selv har
    skrevet er hjemme, trækkes fra bagefter (hjemme_filter). Er en anden af planens linjer med samme navn købt, er varen købt.
    shortcut: kun hele ord og FLERTAL – 'fløde' og 'madlavningsfløde' er to varer; udvid FLERTAL, når et ord dukker op."""
    linjer = [vare.dele(l) for l in _ingredienslinjer(data) if not _fra_lager(l)]
    navne, paa = {x for x, _ in linjer}, [vare.dele(_uden_butik(v)) for v in varer]
    set_ = {_varenavn(v["summary"]) for v in indkob if v["status"] == "completed" and _d(v, "description") in (AI_VARE, AI_MADPAKKE)}

    def daekket(x: str) -> bool:  # 'Beauvais rødkål' på listen dækker 'rødkål' – men 'søde kartofler' ikke 'kartofler', når retterne bruger begge
        return any(h == x or (h and h not in navne and (vare.hel(h, x) or vare.hel(x, h))) for h, _ in paa)

    ud = []
    for v in indkob:
        n = _varenavn(v["summary"])
        if v["status"] == "completed" or _d(v, "description") not in (AI_VARE, AI_MADPAKKE) or not n or n in set_:
            continue
        set_.add(n)
        har = [m for h, m in paa if h == n]
        if not (brug := [m for x, m in linjer if (x == n if har else vare.hel(n, x) and not daekket(x))]):
            continue
        if all(brug + har) and len({m[1] for m in brug + har}) == 1 and brug[0][1] in ("g", "ml", "stk"):
            if (tal := sum(m[0] for m in brug) - sum(m[0] for m in har)) > 0:
                ud.append(f"{_uden_butik(v['summary']).split(' - ')[0].strip()} - {vare.tekst(tal, brug[0][1])}")
        elif not har:  # '1 tsk karry' siger intet om, hvor meget man køber: linjen som før
            ud.append(_uden_butik(v["summary"]))
    return ud


def flet_varer(varer: list[str], nye: list[str]) -> list[str]:
    """Listen med de nye varer – lagt sammen med en linje, der allerede har varen i samme enhed."""
    ud = list(varer)
    for v in nye:
        i = next((i for i, x in enumerate(ud) if vare.laeg_sammen(x, v)), None)
        ud[len(ud) if i is None else i:len(ud) if i is None else i + 1] = [v if i is None else vare.laeg_sammen(ud[i], v)]
    return ud


def ret_koebt(indkob: list[dict], r: dict) -> list[str]:
    """Rettens ingredienslinjer, der er købt (hele ord – 'løg' er ikke 'hvidløg'); aldrig kød fra lageret."""
    kobt = _koebte_navne(indkob)
    return [l.strip() for l in re.split(r"\n|,(?!\d)", ingredienser(r["description"]))
            if l.strip() and not _fra_lager(l)
            and any(vare.hel(n, vare.norm(l)) for n in kobt)]


def hjemme_linjer(indkob: list[dict], madplan: list[dict], i_dag: date) -> str:
    """Varer købt (afkrydset AI-INDKOB) til retter, der ikke blev lavet – uden kød/fisk."""
    k, linjer = kant(i_dag).isoformat(), []
    for r in madplan:
        if _er_ret(r) and r["status"] != "completed" and _d(r, "due") < k:
            linjer += [f"- {l} ({r['summary'].split(' - ')[0]})" for l in ret_koebt(indkob, r) if not er_koed(l)]
    return "\n".join(linjer)


def koebt_til_overs(indkob: list[dict], madplan: list[dict], i_dag: date) -> list[str]:
    """Som hjemme_linjer, men kun varerne: det købte til retter, der ikke blev lavet – uden kød/fisk."""
    return [re.sub(r"^- | \([^()]*\)$", "", l) for l in hjemme_linjer(indkob, madplan, i_dag).split("\n") if l]


def rester_fra(rester: str, udloeb: str, fra: str, ferie: bool = False) -> str:
    """Det, familien har skrevet er hjemme, uden det, der er udløbet før datoen fra. ferie: en uge springes over, så kød og fisk skal
    have en dato, der holder, eller stå i fryseren – ellers regnes det som kasseret."""
    datoer: dict[str, str] = {}
    for p in udloeb.split(";"):
        v, _, d = (x.strip() for x in p.partition("="))
        if (v := vare.norm(v)) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", d):  # "fredag" eller "31/03" er ikke en dato, der holder
            datoer[v] = max(datoer.get(v, ""), d)

    def holder(x: str) -> bool:
        if "frys" in x.lower():
            return True
        n, koed = vare.norm(x), er_koed(x)
        d = [d for v, d in datoer.items() if vare.hel(v, n) and (er_koed(v) or not koed)]  # risens dato redder ikke "kylling med ris"
        return max(d) >= fra if d else not (ferie and koed)

    dele = [x.strip() for x in re.split(r";|\n|,(?!\d)", rester) if x.strip()]
    return rester if all(map(holder, dele)) else "; ".join(filter(holder, dele))


def udloebet(p: dict, i_dag: date) -> str:
    """Pakkens udløbsdato, hvis den er passeret – ellers "". Udløbet mad tilbydes aldrig AI'en (familien får en besked)."""
    u = re.findall(r"udløber (\d{4}-\d{2}-\d{2})", _d(p, "description"))
    return u[0] if u and u[0] < i_dag.isoformat() else ""


def ledige_pakker(lager: list[dict], madplan: list[dict], i_dag: date) -> list[dict]:
    """Lagerpakker, der kan tilbydes: ingen 'Bruges', 'Bruges' efter i dag, eller 'Bruges' før i dag til en ret, der ikke blev lavet."""
    ikke_lavet = [re.sub("^[^-]* - ", "", r["summary"]).strip() for r in madplan if r["status"] == "needs_action"]
    d, ud = i_dag.isoformat(), []
    for p in lager:
        b = BRUGES.findall(_d(p, "description"))
        if not b or b[0][0] > d or (b[0][0] < d and b[0][1].strip() in ikke_lavet):
            ud.append(p)
    return ud


def _stammer(n: str) -> list[str]:
    return ["fisk" if FISK.match(w) else (w[:-1] if w.endswith("e") else w) for w in n.split() if len(w) >= 4]


def _norm(s: str) -> str:
    return re.sub("[^a-zæøå ]", " ", s.lower().replace("(rester)", "").replace("(tilbud)", "")).strip()


def gentaget(sidste: list[str], data: dict | None) -> list[str]:
    """Nye retter, der ligner sidste uges (samme navn, eller over halvdelen af ordstammerne fælles; al fisk = fisk)."""
    if data is None:
        return []
    gamle, ud = [_norm(o) for o in sidste], []
    for k in NOEGLER:
        navn = ret_navn(data.get(k) or "")
        n = _norm(navn)
        a = _stammer(n)
        for o in gamle:
            b = _stammer(o)
            kort = min(len(a), len(b))
            if n == o or (kort > 0 and sum(x in b for x in a) / kort > 0.5):
                ud.append(navn)
    return unik(ud)


# Hvad retten er bygget af, læst i navnet: kødet og det, det serveres i eller med. "Tomatsauce med pasta" og "tomat-flødepasta" har ingen
# ord til fælles, men er samme ret (28/12: hakket kød med tomat og pasta fire uger i træk).
KOED_SLAGS = {"hakket": r"hakke[td]|kødsovs|kødsauce|bolognese|millionbøf|lasagne|fars|frikadelle|karbonade|kødbolle", "kylling": r"kylling|nugget",
              "pølse": r"medister|pølse", "gryde": r"gullasch|gryderet|\bgryde", "kotelet": r"kotelet", "mørbrad": r"mørbrad", "schnitzel": r"schnitzel",
              "strimler": r"strimler|skinkekød|(?<!hakket )(svine|okse|kalve)kød|\bi tern",
              "flæsk": r"flæsk|ribben", "bøf": r"hakkebøf|\bbøf|burger|entrecote|\bsteak", "and": r"\band(e\w*)?\b", "fisk": FISK.pattern}
TIL_SLAGS = {"pasta": r"pasta|spaghetti|lasagne|bolognese|penne|makaroni|kødsovs|kødsauce", "tomat": r"tomat|kødsovs|bolognese|lasagne", "ris": r"\bris\b|risret|risotto",
             "nudler": r"nudel|nudler|\bwok", "mos": r"mos\b", "flødekartofler": r"flødekartof", "kartofler": r"(?<!fløde)kartof(?!felmos)",
             "rodfrugter": r"gulerod|gulerødder|rodfrugt", "suppe": r"suppe", "burger": r"burger", "tortilla": r"taco|wrap|tortilla|burrito|fajita|enchilada", "pizza": r"pizza",
             "hel i ovnen": r"helsteg|ovnsteg|\bhel kylling"}


def _slags(navn: str, ord_: dict[str, str]) -> set[str]:
    return {s for s, m in ord_.items() if re.search(m, navn.lower())}


def fars_i_tomat(navn: str) -> bool:
    """Hakket kød i tomat eller med pasta – den ret, AI'en griber til, når den ikke får andet at vide."""
    return "hakket" in _slags(navn, KOED_SLAGS) and bool(_slags(navn, TIL_SLAGS) & {"tomat", "pasta"})


def ligner(sidste: list[str], data: dict | None) -> list[str]:
    """Nye retter, der er for tæt på sidste uges: navnet ligner, eller det er samme slags kød med samme tilbehør."""
    gamle = [(_slags(o, KOED_SLAGS), _slags(o, TIL_SLAGS)) for o in sidste]
    navne = [ret_navn(str((data or {}).get(k) or "")) for k in NOEGLER]
    ens = gentaget(sidste, data)
    return [n for n in unik(navne) if n in ens or any(_slags(n, KOED_SLAGS) & k and _slags(n, TIL_SLAGS) & t for k, t in gamle)]


def sidste_uge(madplan: list[dict], i_dag: date, historik: list[dict], us: date) -> list[str]:
    """Det, planen ikke må ligne: sidste uges retter – også dem, der ikke blev lavet, for deres kød skal bruges i en ny ret. Kun en ikke lavet
    ret uden råt kød må rykkes med uændret. Fars i tomat eller pasta må ikke komme igen, så længe den står i historikken (4 uger)."""
    holdbar = {r["summary"].split(" - ", 1)[-1].strip() for r in madplan if _er_ret(r) and r["status"] == "needs_action" and not any(
        er_koed(x) and not IKKE_KOED_VARE.search(x) for x in ingredienser(r["description"]).split(","))}
    sidst = (us - timedelta(days=7)).isoformat()
    return unik([*sidste_uges_retter(madplan, i_dag), *(x for u in historik for x in u["retter"]
                                                          if (u["uge"] == sidst or fars_i_tomat(x)) and x not in holdbar)])


def varer(indkobsliste: str | None) -> list[str]:
    s = str(indkobsliste or "").replace("\r", "").strip()
    # liste på én linje: ", " og "; " deler kun, når hvert stykke har en mængde ("Skinke, kogt - 200 g" er én vare; 1,5 kg har intet
    # mellemrum) – ellers som før kun ". " (der også kan knække "Øko. kartofler")
    stk = re.split(r"[.,;] ", s)
    linjer = (s if "\n" in s else "\n".join(stk) if all(re.search(r"\d", x) for x in stk) else s.replace(". ", "\n")).split("\n")
    # flere varer på én linje kun med mellemrum: "Creme fraiche - 100 g Kartofler - 2 kg" (20/12)
    linjer = re.sub(r"( - \d[\d.,]*(?: ?(?:[a-zæøå]+|[LG]|KG|ML|CL|DL|STK|Stk))?(?: \([^)]*\))*) +(?=[A-ZÆØÅ][^\n]*? - \d)", r"\1\n", "\n".join(linjer)).split("\n")
    return [s for s in (x.strip(" .-•") for x in linjer) if s and not re.match(r"(?i)(ingen|intet)\b", s)]


def allergi_fund(data: dict, varer: list[str], allergier: str) -> list[str]:
    """Allergi-ord, der alligevel står i en opskrift eller på indkøbslisten → 'Tirsdag: nødder'. Kun en advarsel: 'mælk' rammer også
    'kokosmælk', så familien ser selv efter (shortcut: ren delstreng, ingen ordbog over varer med allergener)."""
    ord_ = [o for o in (x.strip().lower() for x in re.split(r"[,;/\n]| og ", allergier or "")) if len(o) >= 2]
    har = lambda o, t: o in t if len(o) >= 3 else re.search(r"(?<!\w)" + re.escape(o), t) is not None  # noqa: E731 – "æg" ja, "læg" nej
    mpk = f"{data.get('madpakker') or ''}\n{data.get('madpakke_indkob') or ''}".lower()
    ud = [f"{d}: {o}" for k, d in zip(NOEGLER, NAVNE) for o in ord_ if har(o, str(data.get(k) or "").split("FREMGANGSMÅDE:")[0].lower())]
    return (ud + [f"Indkøbslisten: {o}" for o in ord_ if any(har(o, v.lower()) for v in varer)]
            + [f"Madpakkerne: {o}" for o in ord_ if har(o, mpk)])


def plan_fejl(data: dict | None, vareliste: list[str], dage: tuple[str, ...] = NOEGLER, har_hjemme: bool = False) -> str:
    """"" når planen er hel – ellers hvad der mangler (vises for brugeren). Opskrifter og indkøb tjekkes hver for sig. Alle planens
    dage skal have en hel opskrift (≥ 250 tegn med navn, ingredienser og fremgangsmåde), og feltet indkobsliste skal findes.
    Listen skal have ≥ 8 varer (2 pr. dag ved halv uge) – undtagen når familien har noget hjemme (lager, rester, købte varer):
    så kan planen være dækket uden indkøb."""
    if data is None or not isinstance(data.get("indkobsliste"), str):
        return "svaret manglede indkøbslisten"
    for k in dage:
        o = data.get(k) or ""
        o = o if isinstance(o, str) else ""
        # store/små bogstaver ligegyldige (beskrivelse() retter dem); portionsafsnittet springer AI'en over ved én person
        mangler = [n for n, ok in (("navn", ret_navn(o)), ("INGREDIENSER", "INGREDIENS" in o.upper()),
                                   ("FREMGANGSMÅDE", "FREMGANG" in o.upper())) if not ok] + (["mindst 250 tegn"] if len(o) < 250 else [])
        if mangler:  # præcis årsag, så en bruger kan sende den videre fra loggen
            return f"opskriften til {NAVNE[NOEGLER.index(k)].lower()} var ikke hel ({len(o)} tegn, mangler {', '.join(mangler)})"
    if not (har_hjemme or len(vareliste) >= min(8, 2 * len(dage))):
        return f"indkøbslisten havde kun {len(vareliste)} varer"
    return ""


# Smagsgivere ud over salt, peber og fedt – og det, der kan være sovs, dressing eller saft i retten. Kun til at bede AI'en om en bedre opskrift.
SMAGSGIVER = re.compile(r"(?i)løg|karry|paprika|oregano|timian|rosmarin|basilikum|spidskommen|chili|cayenne|koriander|kanel|muskat|kardemomme|"
                        r"gurkemeje|ingefær|laurbær|sennep|porre|persille|dild|estragon|salvie|mynte|citron|\blime|eddike|balsamico|so[jy]a|teriyaki|"
                        r"østers|fiskesauce|bouillon|fond\b|kapers|peberrod|pesto|parmesan|tomatpur|\bvin\b|hvidvin|rødvin|worcester|krydderi|masala")
SOVS = re.compile(r"(?i)sovs|sauce|fløde|fraiche|dressing|yoghurt|skyr|tomat|bouillon|fond\b|kokosmælk|\bdip|remoulade|mayonnaise|pesto|salsa|"
                  r"ketchup|so[jy]a|teriyaki|hummus|guacamole|tzatziki")


# Det, der gør en ret med hakket kød i tomat eller pasta sjov at spise (28/12: "tam og kedelig … det mangler noget spræl").
PIFT = re.compile(r"(?i)majs|cocktailpølse|bacon|\bost\b|\w+ost\b|mozzarella|parmesan|cheddar|\bfeta|oliven|peberfrugt|champignon|squash|spinat|bønne|"
                  r"nacho|tortillachips|syltede|sprøde|ristede løg|pesto|ananas")

# "smørdampede kartofler" i navnet: tilberedningen og det, den gælder
METODE = re.compile(r"(\w*(damp|bag|steg|rist|glaser|mariner|grill|brais|gratin|karamel|sauter|stuv)\w*) (\w{5,})")


def tynde_opskrifter(data: dict) -> dict[str, list[str]]:
    """Dage, hvor opskriften er hel, men mangler smag, sovs eller en forklaring → {nøgle: hvad der mangler}."""
    ud = {}
    for k in NOEGLER:
        navn = ret_navn(str(data.get(k) or "")).lower()
        if not navn or re.search("pandekage|vaffel|vafler|grød", navn):  # skal ikke have sovs og krydderier
            continue
        t = beskrivelse(str(data[k]))
        ing = re.split(r",(?!\d)|\n", ingredienser(t).lower())
        frem = (t.split("FREMGANGSMÅDE:") + [""])[1].split("MIN PORTION:")[0].lower()
        trin = re.split(r"(?:^|\s)\d+[.)]\s", frem)[1:]
        if f := [n for n, d in (("mindst to smagsgivere ud over salt og peber", sum(1 for x in ing if SMAGSGIVER.search(x)) < 2),
                                ("en sovs, dressing eller dip", not SOVS.search(" ".join([navn, *ing, frem]))),
                                ("mindst to ting, der giver retten spræl (fx majs, cocktailpølser, peberfrugt eller revet ost)",
                                 fars_i_tomat(navn) and sum(1 for x in ing if PIFT.search(x)) < 2),
                                ("6-10 trin, der forklarer hver del", len(trin) < 6)) if d] + [
                f"et trin, der siger, hvordan man laver {m[0]} {m[2]} (eller et enklere navn)" for m in METODE.findall(navn)
                if any(m[2][:5] in x for x in ing) and not any(m[2][:5] in x and m[1] in x for x in trin)]:
            ud[k] = f
    return ud


def hjemme_filter(vareliste: list[str], hjemme: str, rester: str, basisvarer: list[str] | None = None) -> list[str]:
    """Indkøbslisten minus det, der er hjemme: samme vare (præcist navn eller kontrolleret synonym) – aldrig et delvist ord.
    Mængder trækkes fra, når enhederne kan sammenlignes (1 kg ris − 100 g hjemme = 900 g); ellers bevares varen med "tjek lager".
    Aktive basisvarer (fx salt, sort peber, olie til stegning) kommer ikke på listen."""
    daekket = basis.daekker(basis.aktive(None) if basisvarer is None else basisvarer)
    h, ud = vare.hjemme_poster(hjemme, rester), []
    for v in vareliste:
        if vare.dele(v)[0] in daekket:
            continue
        if (m := vare.mangler(v, h)) is not None:
            ud.append(m)
    return ud


def lager_linjer(data: dict, pakker: list[dict]) -> list[str]:
    """AI'ens fra_lager ('Dag: nummer'); tomt → '(fra lager [N] og [M])' læst i opskrifterne."""
    if not pakker:
        return []
    fl = data.get("fra_lager") or []
    ud = [s for s in (str(x).strip() for x in (fl if isinstance(fl, list) else str(fl).split("\n"))) if s]
    if not ud:
        for k, d in zip(NOEGLER, NAVNE):
            for m in re.findall(r"lager[^\d\n]{0,3}(\d+)(?:\]?,? og \[?(\d+))?", (data.get(k) or "").split("FREMGANGSMÅDE:")[0]):
                ud += [f"{d}: {n}" for n in m if n]
    return ud


def lager_brug(linjer: list[str], pakker: list[dict], data: dict, uge_start: date, i_dag: date) -> list[dict]:
    """Kobler hver linje til en pakke (nummer, ellers navnet) og en dag fra i dag → {uid, beskrivelse med 'Bruges dato: ret'}."""
    dage = {n.lower(): i for i, n in enumerate(NAVNE)}
    brugt, ud = [], []
    for t in map(str, linjer):
        dag = (t.split(":")[0].split() or [""])[0].lower()
        rest = t.split(":", 1)[-1]
        tal = re.findall(r"\d+", rest)
        nr = int(tal[0]) if tal and 1 <= int(tal[0]) <= len(pakker) and int(tal[0]) not in brugt else 0
        if nr == 0:
            nr = next((i for i, p in enumerate(pakker, 1) if i not in brugt and vare.hel(p["summary"].lower(), rest.lower())), 0)
        if dag in dage and nr > 0 and uge_start + timedelta(days=dage[dag]) >= i_dag:
            p = pakker[nr - 1]
            ret = trunc90(ret_navn(data.get(NOEGLER[dage[dag]]) or ""))
            brugt.append(nr)
            ud.append({"uid": p["uid"], "beskrivelse": f"{_d(p, 'description').split(chr(10))[0]}\nBruges "
                                                         f"{(uge_start + timedelta(days=dage[dag])).isoformat()}: {ret}"})
    return ud


def kod_nulstil(pakker: list[dict], brug: list[dict]) -> list[str]:
    brugte = [b["uid"] for b in brug]
    return [p["uid"] for p in pakker if "description" in p and re.search("Bruges", p["description"] or "") and p["uid"] not in brugte]


def kod_for_sent(pakker: list[dict], brug: list[dict], uge_start: date) -> list[str]:
    """Kølepakker, der udløber senest ugens søndag og ikke er planlagt – eller planlagt efter udløb."""
    slut, ud = uge_start + timedelta(days=6), []
    for p in pakker:
        u = re.findall(r"udløber (\d{4}-\d{2}-\d{2})", _d(p, "description"))
        if u and date.fromisoformat(u[0]) <= slut:
            udd = date.fromisoformat(u[0])
            b = [x["beskrivelse"] for x in brug if x["uid"] == p["uid"]]
            br = re.findall(r"Bruges (\d{4}-\d{2}-\d{2})", b[0] if b else "")
            if not br or date.fromisoformat(br[0]) > udd:
                pl = date.fromisoformat(br[0]) if br else None
                ud.append(f"{p['summary']} (udløber {udd.day}/{udd.month}" + (f", planlagt {pl.day}/{pl.month}" if pl else ", ikke planlagt") + ")")
    return ud


def lager_raekker(pakker: list[dict], dage: tuple[str, ...]) -> bool:
    """Kødpakkerne rækker til ugen (mindst 5, eller én pr. dag i en kort uge): så kommer alt kød fra dem. Ellers købes resten."""
    return sum(bool(KOED_VARE.search(p["summary"]) and not IKKE_KOED_VARE.search(p["summary"])) for p in pakker) >= max(1, min(5, len(dage)))


def kod_fjernet(vareliste: list[str], pakker: list[dict], data: dict | None = None) -> list[str]:
    """Kødvarer, der fjernes fra indkøbslisten, når der er et lager. data = planen, når pakkerne ikke rækker til ugen: så fjernes kun det
    kød, opskrifterne alene tager fra pakkerne."""
    koed = [v for v in vareliste if KOED_VARE.search(v) and not IKKE_KOED_VARE.search(v)] if pakker else []
    if data is None:
        return koed
    linjer = _ingredienslinjer(data)
    bruger = lambda v, fra: any(_fra_lager(l) == fra and vare.hel(_varenavn(v), vare.norm(l)) for l in linjer)  # noqa: E731
    return [v for v in koed if bruger(v, True) and not bruger(v, False)]


def udloeb_kontrol(data: dict, udloeb: str, uge_start: date) -> tuple[dict, str]:
    """Varer med udløbsdato i ugen: ligger første ret med varen efter datoen, byttes den med dagens ret. → (ny data, besked)."""
    orden, msgs = list(NOEGLER), []
    fra = next((i for i, k in enumerate(NOEGLER) if k in data), 0)  # midt i ugen: dagene før er ikke med
    for p in udloeb.split(";"):
        if "=" not in p:
            continue
        vare, dato = p.split("=")[0].strip().lower(), p.split("=")[1].strip()
        ok = len(vare) >= 3 and re.match(r"^\d{4}-\d{2}-\d{2}$", dato)
        try:
            d = date.fromisoformat(dato) if ok else uge_start
        except ValueError:  # bevidst forskel: YAML'en fejlede helt (ingen kontrol); her springes kun den dato over
            continue
        di = (d - uge_start).days
        while ok and fra < di <= 6 and orden[di] not in data:  # dag uden aftensmad: retten laves dagen før
            di -= 1
        if ok and fra <= di <= 6:
            f = -1
            for i in range(7):
                txt = (data.get(orden[i]) or "").lower()
                ingr = txt.split("ingredienser:")[1].split("fremgangsm")[0] if "ingredienser:" in txt else ""
                if f < 0 and vare in ingr:
                    f = i
            if f < 0:
                msgs.append(f"{vare} udløber {d:%d/%m}, men ingen ret i planen bruger den.")
            elif f > di:
                na, nb = ret_navn(data[orden[f]]), ret_navn(data[orden[di]])
                orden[f], orden[di] = orden[di], orden[f]
                msgs.append(f"{vare} udløber {d:%d/%m}: {na} er flyttet fra {NAVNE[f]} til {NAVNE[di]}, og {nb} til {NAVNE[f]}.")
        elif ok and di < 0:
            msgs.append(f"{vare} udløb {d:%d/%m}, før planens mandag, så den er ikke planlagt – tjek den.")
        elif ok and di < fra:
            msgs.append(f"{vare} udløber {d:%d/%m}, før planen starter, så den er ikke planlagt – tjek den.")
    return {k: (data[orden[NOEGLER.index(k)]] if k in NOEGLER else v) for k, v in data.items()}, " ".join(msgs)


FELTER = re.compile(r"\.?\s*(FORBEREDELSESTID|TILBEREDNINGSTID|SAMLET TID|INGREDIENSER|FREMGANG\w*M\wDE|MIN PORTION|"
                    r"FAMILIENS PORTIONER|TILBEHØR|FORBEREDELSE):", re.IGNORECASE)


def beskrivelse(tekst: str) -> str:
    """Opskriften som den gemmes: felterne på egne linjer, og FREMGANGSMÅDE stavet ens (opskriftssiderne læser dem)."""
    # .strip(): HA's skabeloner fjerner altid mellemrum i enderne af resultatet
    t = (f"{AI_RET}\n" + re.sub(r"(?m)^FREMGANG\w*M\wDE:", "FREMGANGSMÅDE:", FELTER.sub(lambda m: f"\n{m.group(1).upper()}:", tekst))).strip()
    # AI'en skriver nogle gange ingredienserne på én linje med punktum imellem (prøven 20/12): hver på sin egen linje
    return re.sub(r"(?<=\nINGREDIENSER:)[\s\S]*?(?=\.?\s*FREMGANG|\n[A-ZÆØÅ ]{6,}:|$)", lambda m: re.sub(r"\.\s+(?=[A-ZÆØÅ])", "\n", m[0]), t)


def ret_titel(noegle: str, tekst: str, i_dag: date) -> str:
    dag = "Næste søndag" if noegle == "sondag" and i_dag.weekday() == 6 else NAVNE[NOEGLER.index(noegle)]
    return f"{dag} - {trunc90(ret_navn(tekst))}".strip()


def gamle_retter(madplan: list[dict], i_dag: date) -> list[str]:
    """AI-retter, der fjernes ved ny plan – undtagen dagens søndagsret (laves planen søndag)."""
    return [r["uid"] for r in madplan if _er_ret(r) and not (i_dag.weekday() == 6 and _d(r, "due") == i_dag.isoformat())]


def gamle_varer(indkob: list[dict]) -> list[str]:
    return [v["uid"] for v in indkob if _d(v, "description") in (AI_VARE, AI_MADPAKKE, "Genereret af Gemini")]


def madpakker(tekst: str | None, uge_start: date) -> dict[str, str]:
    """AI'ens 'Mandag: …'-linjer → {dato: madpakke}. Linjer uden en kendt hverdag springes over."""
    ud = {}
    for linje in str(tekst or "").replace("\r", "").split("\n"):
        dag, _, indhold = linje.strip(" -•").partition(":")
        if (d := dag.strip().capitalize()) in NAVNE[:5] and indhold.strip():
            ud[(uge_start + timedelta(days=NAVNE.index(d))).isoformat()] = indhold.strip()[:300]
    return ud


def historik_retter(data: dict) -> list[str]:
    return [trunc90(ret_navn(data.get(k) or "")) for k in NOEGLER if k in data]


def naeste_sondag(madplan: list[dict], i_dag: date) -> tuple[list[tuple[str, str]], list[str]]:
    """Mandag–lørdag: "Næste søndag - …" omdøbes til "Søndag - …", og den gamle søndagsret (dato før i dag) fjernes.
    → (omdøb [(uid, nyt navn)], fjern [uid]). Intet "Næste søndag" = intet sker."""
    plan = [r for r in madplan if "description" in r and re.search(f"^{AI_RET}", r["description"] or "")]
    naeste = [r for r in plan if re.search("^Næste søndag - ", r["summary"])]
    if i_dag.weekday() == 6 or not naeste:
        return [], []
    gamle = [r["uid"] for r in plan if re.search("^Søndag - ", r["summary"]) and "due" in r and r["due"] < i_dag.isoformat()]
    return [(r["uid"], f"Søndag - {r['summary'].split(' - ', 1)[1]}") for r in naeste], gamle


def hver_uge(indkob_koebt: list[dict]) -> list[str]:
    """Egne varer med beskrivelsen HVER-UGE kommer på listen igen, når ugens plan er lavet."""
    return [v["uid"] for v in indkob_koebt if "description" in v and v["description"] == "HVER-UGE"]


def kod_uden_lager(data: dict, linjer: list[str], pakker: list[dict]) -> list[str]:
    """Retter med kød, der ikke kommer fra lageret, selvom der er pakker (AI'en valgte et kødtilbud). Navnet – udloeb_kontrol kan bytte dage."""
    brugt = {str(x).split(":")[0].strip().lower() for x in linjer}
    return [ret_navn(str(data[k])) for k, d in zip(NOEGLER, NAVNE) if pakker and d.lower() not in brugt and any(
        KOED_VARE.search(x) and not IKKE_KOED_VARE.search(x) and "lager" not in x.lower()
        for x in re.split(r",(?!\d)|\n", beskrivelse(str(data.get(k) or "")).split("FREMGANGSMÅDE:")[0].split("INGREDIENSER:")[-1]))]


def lager_besked(linjer: list[str], brug: list[dict], fjernet: list[str], for_sent: list[str], uden: list[str] = ()) -> str:
    """Beskeden 'Madplan · lager' (tidl. 'Madplan · kødlager'; 'Gemini' → 'AI'en', listen hedder nu Lager)."""
    return ("AI'en brugte ikke lageret, så der kommer ingen påmindelser om optøning denne uge. " if not brug else "") + (
        f"{len(linjer) - len(brug)} af {len(linjer)} pakker fra AI'en kunne ikke kobles til en dag fra i dag ({'; '.join(linjer)}). "
        "De får ingen påmindelse og står stadig på listen Lager – kryds dem selv af, når de bruges. " if 0 < len(brug) < len(linjer) else "") + (
        f"Fjernet fra indkøbslisten, fordi kødet er hjemme: {', '.join(fjernet)}. Tilføj selv det, der alligevel skal købes. " if fjernet else "") + (
        f"Kød, der ikke kommer fra lageret: {', '.join(uden)}. Byt retten til en pakke fra lageret, eller køb kødet selv. " if uden else "") + (
        f"Kølepakker, der ikke bliver brugt, før de udløber: {'; '.join(for_sent)}. Læg dem i fryseren i tide, eller brug dem tidligere med "
        "Byt to dage." if for_sent else "")
