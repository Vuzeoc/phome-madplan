"""Familien: alder, portioner, kur (ugetab og anbefalet kalorietal). Rene funktioner uden HA – testes i tests/test_familie.py."""
from __future__ import annotations

import math
from datetime import date, timedelta

from homeassistant.util import dt as dt_util

# Energibehov i forhold til en gennemsnitlig voksen (10,15 MJ/dag = middel af mænd 11,3 og kvinder 9,0 ved PAL 1,6).
# NNR 2023 tabel 10: 1–3 år 4,6 MJ, 4–6 år 6,3 MJ, 7–10 år 7,8 MJ. 11–14 år: EFSA (12 år ca. 2.000–2.200 kcal ≈ 8,8 MJ).
# Under 1 år spiser ikke familiens aftensmad. (fra_alder, faktor) – første række, hvor alderen er >= fra_alder, nedefra.
FAKTORER = ((15, 1.0), (11, 0.87), (7, 0.77), (4, 0.62), (1, 0.45), (0, 0.0))
KCAL_PR_KG = 7700  # fedt
AKTIVITET = {"stillesiddende": 1.2, "let": 1.375, "moderat": 1.55, "meget": 1.725}  # Mifflin-St Jeor × PAL
GULV = {"mand": 1500, "kvinde": 1200}  # laveste kalorietal uden lægeopsyn
MAKS_UGETAB = 1.5  # kg/uge – højere afvises (som den gamle input_number.vaegt_ugetab)
ADVAR_UGETAB = 1.0
VOKSEN = 18


def dato_fra_tekst(tekst: str, i_dag: date) -> date | None:
    """Fødselsdato skrevet som tekst (ingen kalender at bladre tilbage i): 12-03-2016, 12.3.2016, 12/3/2016, 12032016, 120316, 12-3-16
    eller 2016-03-12. To-cifret år: senest i år = 2000-tallet, ellers 1900-tallet. None = ugyldig, i fremtiden eller før 1900."""
    import re  # noqa: PLC0415
    t = str(tekst or "").strip()
    if m := re.fullmatch(r"(\d{4})-(\d{1,2})-(\d{1,2})", t):
        a, md, d = m.groups()
    elif m := re.fullmatch(r"(\d{1,2})[-./ ](\d{1,2})[-./ ](\d{4}|\d{2})", t) or re.fullmatch(r"(\d{2})(\d{2})(\d{4}|\d{2})", t):
        d, md, a = m.groups()
        if len(a) == 2:
            a = str((2000 if int(a) <= i_dag.year % 100 else 1900) + int(a))
    else:
        return None
    try:
        dato = date(int(a), int(md), int(d))
    except ValueError:
        return None
    return dato if date(1900, 1, 1) <= dato <= i_dag else None


def dansk_dato(v) -> str:
    """Gemt ÅÅÅÅ-MM-DD vist som DD-MM-ÅÅÅÅ i formularen; andet (fx en fejlindtastning) vises som skrevet."""
    try:
        return date.fromisoformat(v).strftime("%d-%m-%Y")
    except (TypeError, ValueError):
        return str(v or "")


def alder(foedt: date, dag: date) -> int:
    return dag.year - foedt.year - ((dag.month, dag.day) < (foedt.month, foedt.day))


def faktor(aar: int) -> float:
    return next(f for fra, f in FAKTORER if aar >= fra)


def portion(foedt: date, dag: date, fast: float | None = None) -> float:
    """Personens andel af en voksenportion: fast, hvis familien har sat den (fx den yngste), ellers efter alder."""
    return faktor(alder(foedt, dag)) if fast is None else fast


def fravaer(dag: date, ugedage: list[int], uger: int = 1, start: date | None = None) -> bool:
    """Fast fravær: dagens ugedag (0 = mandag) er valgt, og ved hver N. uge ligger dagen i en periode – de 7 dage fra startdatoen,
    gentaget hver N. uge (fx start fredag 11/12, hver 2. uge, fre–tir: 11/12–15/12, 25/12–29/12 …)."""
    if dag.weekday() not in ugedage:
        return False
    return uger <= 1 or start is None or (dag - start).days % (7 * uger) < 7


def kalender_dage(events: list[dict], ord_: str | None, fra: date, dage: int) -> set[str]:
    """Datoer, hvor en begivenhed dækker kl. 18 (aftensmaden). Heldagsbegivenheder slutter dagen før slutdatoen.
    ord_: kun begivenheder med ordet i titlen (store/små bogstaver er ens); tomt = alle personens begivenheder."""
    ud = set()
    for e in events:
        if ord_ and ord_.strip().lower() not in str(e.get("summary") or "").lower():
            continue
        start, slut = (dt_util.as_local(dt_util.parse_datetime(t)) if len(t) > 10 else dt_util.start_of_local_day(date.fromisoformat(t))
                       for t in (str(e["start"]), str(e["end"])))
        for i in range(dage):
            kl18 = dt_util.start_of_local_day(d := fra + timedelta(days=i)) + timedelta(hours=18)
            if start <= kl18 < slut:
                ud.add(d.isoformat())
    return ud


def portioner(personer: list[tuple[date, float | None]], dag: date, justering: float = 100) -> float:
    """Voksenportioner til aftensmaden. justering i procent (familier spiser forskelligt)."""
    return round(sum(portion(f, dag, fast) for f, fast in personer) * justering / 100, 2)


def ugetab(tab_kg: float, dag: date, slut: date) -> float | None:
    """kg pr. uge for at nå målet til tiden; None, hvis slutdatoen ikke ligger efter i dag."""
    dage = (slut - dag).days
    return round(tab_kg / dage * 7, 2) if dage > 0 else None


def forbrug(vaegt: float, hoejde: float, aar: int, koen: str, aktivitet: str = "let") -> float:
    """Dagligt energiforbrug (kcal) – Mifflin-St Jeor × aktivitetsniveau."""
    return (10 * vaegt + 6.25 * hoejde - 5 * aar + (5 if koen == "mand" else -161)) * AKTIVITET[aktivitet]


def kcal_forslag(vaegt: float, hoejde: float, aar: int, koen: str, tab_kg: float, dag: date, slut: date,
                 aktivitet: str = "let") -> dict:
    """Vejledende dagligt kalorietal. Går aldrig under gulvet; kræver målet det, foreslås en senere slutdato."""
    tdee = forbrug(vaegt, hoejde, aar, koen, aktivitet)
    dage = max((slut - dag).days, 1)
    gulv = GULV[koen]
    raa = tdee - tab_kg * KCAL_PR_KG / dage
    kcal = max(gulv, int(round(raa / 10) * 10))
    senere = None
    if raa < gulv and tdee > gulv:
        senere = date.fromordinal(dag.toordinal() + math.ceil(tab_kg * KCAL_PR_KG / (tdee - gulv)))
    return {"kcal": kcal, "forbrug": int(round(tdee / 10) * 10), "senere_slut": senere}


def valider_person(foedt: date, kur: bool, dag: date) -> dict:
    return {"kur": "kun_voksne"} if kur and alder(foedt, dag) < VOKSEN else {}


def valider_kur(tab_kg: float, slut: date, dag: date) -> dict:
    u = ugetab(tab_kg, dag, slut)
    if u is None:
        return {"slutdato": "dato_fortid"}
    if u > MAKS_UGETAB:
        return {"slutdato": "for_hurtigt"}
    return {}


def valider_kcal(kcal: float, koen: str) -> dict:
    return {"kcal": "for_lavt"} if kcal < GULV[koen] else {}
