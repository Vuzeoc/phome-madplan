"""Lørdagsspørgsmålet, spærren og påmindelsen (tvilling: 'Madplan - lørdag', script.madplan_behandl_svar, madplan_paamind, frigiv)."""
from __future__ import annotations

from datetime import date

from .plan import AI_RET, ingredienser
from .uge import kant

UGEDAGE = ("søndag", "mandag", "tirsdag", "onsdag", "torsdag", "fredag", "lørdag")


def _foer_kant(r: dict, i_dag: date) -> bool:
    return (r.get("due") or "") < kant(i_dag).isoformat()


def retter_at_kvittere(madplan: list[dict], i_dag: date) -> list[dict]:
    """Planens retter før dagens/kommende søndag – dem spørges der om (dagens søndagsret spises først i aften)."""
    return [{"uid": r["uid"], "dag": r["summary"].split(" - ")[0].strip().lower(), "navn": r["summary"],
             "lavet": r["status"] == "completed", "ingr": ingredienser(r["description"]).strip()[:250]}
            for r in madplan if (r.get("description") or "").startswith(AI_RET) and _foer_kant(r, i_dag)]


def mangler(aabne: list[dict], i_dag: date) -> list[str]:
    """Åbne retter med dato før kant (spærren og påmindelsen – alle åbne punkter med dato, ikke kun AI-retter)."""
    return [r["summary"] for r in aabne if "due" in r and _foer_kant(r, i_dag)]


def tekst(svar) -> str:
    t = str(svar).strip() if svar is not None else ""
    return "" if t.lower() in ("unknown", "unavailable", "none") else t


def uden_indhold(t: str) -> bool:
    """Svaret er kun skilletegn, fx "." eller "-" – skrevet for at komme videre. 👍 og "?" er et svar og går til AI'en."""
    return bool(t) and not t.strip(" .,;:-–—_")


def tolk(ai: dict | None) -> tuple[bool, list[str], str, str]:
    """AI'ens svar → (forstået, ikke_lavet, rester, udløb). Forkerte typer = ikke forstået / tomt."""
    d = ai if isinstance(ai, dict) else {}
    il = d.get("ikke_lavet")
    ikke = [str(x).lower() for x in il] if isinstance(il, (list, tuple)) else []
    rester = d["rester"].strip()[:250] if isinstance(d.get("rester"), str) else ""
    udloeb = d["udloeb"].strip()[:250] if isinstance(d.get("udloeb"), str) else ""
    return d.get("forstaaet") is True, ikke, rester, udloeb


def status(ikke_lavet: list[str], rester: str) -> str:
    """Svarets kvittering (højst 255 tegn – den står i et tekstfelt)."""
    start = "✓ " + ("Tak! Alle ugens retter er markeret som lavet." if not ikke_lavet
                    else f"Tak! Ikke lavet: {', '.join(ikke_lavet)}. Holdbare retter rykkes med til næste uge.")
    slut = " Det bruges i søndagens madplan."
    plads = 255 - len(start) - len(slut) - 9
    h = rester if len(rester) <= plads else rester[:plads - 1] + "…"
    return start + (f" Hjemme: {h}" if rester else "") + slut


def ikke_forstaaet(t: str) -> str:
    return f'Forstod ikke "{t}". Intet er ændret. Skriv fx "tirsdag og torsdag, kylling 17/11" eller tryk Alt blev lavet.'[:255]


def prompt(i_dag, retter: list[dict], tekst_: str, rester: str, udloeb: str) -> str:
    """AI'ens opgave: forstå lørdagssvaret (tvilling: script.madplan_behandl_svar)."""
    from .prompt_tekst import SVAR_REGLER, SVAR_SPURGT, SVAR_TIDLIGERE  # noqa: PLC0415
    return (f"I dag er det {i_dag:%d/%m/%Y}. Ugens retter fra madplanen:\n"
            + "".join(f"- {r['navn']} ({'markeret som lavet' if r['lavet'] else 'markeret som IKKE lavet'}): {r['ingr']}\n" for r in retter)
            + SVAR_SPURGT + tekst_ + SVAR_TIDLIGERE + rester.replace("unknown", "") + '", udloeb="' + udloeb.replace("unknown", "")
            + SVAR_REGLER).strip()
