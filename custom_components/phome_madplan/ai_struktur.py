"""AI-svarenes struktur (ai_task.generate_data) – ordret fra den gamle YAML. UGEPLAN["butik"] udfyldes med de valgte butikker."""
# fmt: off
UGEPLAN = {'mandag': {'description': 'Mandagens komplette opskrift', 'required': True, 'selector': {'text': None}},
 'tirsdag': {'description': 'Tirsdagens komplette opskrift', 'required': True, 'selector': {'text': None}},
 'onsdag': {'description': 'Onsdagens komplette opskrift', 'required': True, 'selector': {'text': None}},
 'torsdag': {'description': 'Torsdagens komplette opskrift', 'required': True, 'selector': {'text': None}},
 'fredag': {'description': 'Fredagens komplette opskrift', 'required': True, 'selector': {'text': None}},
 'lordag': {'description': 'Lørdagens komplette opskrift', 'required': True, 'selector': {'text': None}},
 'sondag': {'description': 'Søndagens komplette opskrift', 'required': True, 'selector': {'text': None}},
 'gaettede_rester': {'description': 'Kort sætning, højst 200 tegn, om hvilke rester du regner med, og hvor de bruges.',
                     'required': True,
                     'selector': {'text': None}},
 'butik': {'description': '{butik}', 'required': True, 'selector': {'text': None}},
 'begrundelse': {'description': 'Én til to korte sætninger om hvorfor butikken blev valgt (fx hvilke tilbud).',
                 'required': True,
                 'selector': {'text': None}},
 'indkobsliste': {'description': 'Samlet indkøbsliste med én vare og mængde på hver linje.',
                  'required': True,
                  'selector': {'text': None}},
 'fra_lager': {'description': 'Kun når der er et KØDLAGER: hver pakke der bruges, som Dag: nummer (fx Tirsdag: 3). Ellers en tom '
                              'liste.',
               'required': False,
               'selector': {'text': {'multiple': True}}}}

SVAR = {'forstaaet': {'description': 'Forstod du svaret?', 'required': True, 'selector': {'boolean': {}}},
 'ikke_lavet': {'description': 'Ugedage hvor retten IKKE blev lavet',
                'required': True,
                'selector': {'select': {'multiple': True,
                                        'options': ['søndag', 'mandag', 'tirsdag', 'onsdag', 'torsdag', 'fredag', 'lørdag']}}},
 'rester': {'description': 'Varer hjemme fra ikke-lavede retter inkl. udløbsdato på kød/fisk',
            'required': True,
            'selector': {'text': {}}},
 'udloeb': {'description': 'Udløbsdatoer på kød/fisk som vare=ÅÅÅÅ-MM-DD adskilt af semikolon, tom hvis ingen',
            'required': True,
            'selector': {'text': {}}}}

BYT_RET = {'navn': {'description': 'Rettens navn', 'required': True, 'selector': {'text': None}},
 'forberedelsestid': {'description': 'Antal minutter, fx 10 min', 'required': True, 'selector': {'text': None}},
 'tilberedningstid': {'description': 'Antal minutter, fx 25 min', 'required': True, 'selector': {'text': None}},
 'samlet_tid': {'description': 'Antal minutter i alt, fx 35 min', 'required': True, 'selector': {'text': None}},
 'ingredienser': {'description': 'Alle ingredienser med mængde først, ét element pr. ingrediens, fx "400 g kyllingebryst"',
                  'required': True,
                  'selector': {'text': {'multiple': True}}},
 'trin': {'description': '5-9 korte trin med varme, tid og mængde, ét element pr. trin',
          'required': True,
          'selector': {'text': {'multiple': True}}},
 'min_portion': {'description': 'Portionen til den, der er på kur, med mængder og skøn over kcal og protein (skriv Ingen, hvis ingen er på kur)',
                 'required': True,
                 'selector': {'text': None}},
 'familiens_portioner': {'description': 'Resten af familien deler resten – ingen mængder; kun kort, hvis noget skal tilpasses til børnene',
                         'required': True,
                         'selector': {'text': None}},
 'forberedelse': {'description': 'Hvad der kan laves dagen før, eller Intet', 'required': True, 'selector': {'text': None}},
 'mangler': {'description': 'Kun det, der skal købes ekstra, ét element pr. vare som "Vare - mængde". Tom liste, hvis intet '
                            'mangler.',
             'required': True,
             'selector': {'text': {'multiple': True}}}}

EN_RET = {'navn': {'description': 'Rettens navn', 'required': True, 'selector': {'text': None}},
 'tid': {'description': 'Samlet tid, fx 30 minutter', 'required': True, 'selector': {'text': None}},
 'ingredienser': {'description': 'Alle ingredienser med mængde, ét element pr. ingrediens',
                  'required': True,
                  'selector': {'text': {'multiple': True}}},
 'mangler': {'description': 'Kun det, familien IKKE har og skal købe, ét element pr. vare som "Vare - mængde". Tom liste, hvis '
                            'intet mangler.',
             'required': True,
             'selector': {'text': {'multiple': True}}},
 'trin': {'description': '4-8 korte trin med varme, tid og mængde, ét element pr. trin',
          'required': True,
          'selector': {'text': {'multiple': True}}}}

# fmt: on


def rens(struktur: dict, data) -> tuple[dict | None, str]:
    """AI'ens svar tjekket mod strukturen, der blev sendt med: (renset svar, "") eller (None, hvad der var galt).
    Tolerant, hvor det er ufarligt (tal som tekst, én tekst i stedet for en liste, valg med store bogstaver), ellers afvist –
    så kalderen giver sin "AI'en svarede ikke"-besked, og intet eksisterende ændres."""
    if not isinstance(data, dict):
        return None, "svaret er ikke et objekt"
    ud = dict(data)
    for felt, d in struktur.items():
        v, sel = ud.get(felt), d.get("selector") or {}
        if v is None:
            if d.get("required"):
                return None, f"{felt} mangler"
            continue
        if "boolean" in sel:
            if isinstance(v, str) and v.strip().lower() in ("true", "false"):
                v = v.strip().lower() == "true"
            if not isinstance(v, bool):
                return None, f"{felt} er ikke sand/falsk"
        elif "select" in sel:
            valg = [str(x).lower() for x in sel["select"].get("options", [])]
            liste = v if isinstance(v, list) else [v]
            if not all(isinstance(x, str) and x.strip().lower() in valg for x in liste):
                return None, f"{felt} har et ugyldigt valg"
            v = [x.strip().lower() for x in liste] if sel["select"].get("multiple") else liste[0].strip().lower()
        elif "text" in sel:
            if (sel.get("text") or {}).get("multiple"):
                liste = v.split("\n") if isinstance(v, str) else v
                if not isinstance(liste, list) or not all(isinstance(x, (str, int, float)) for x in liste):
                    return None, f"{felt} er ikke en liste af tekster"
                v = [str(x) for x in liste]
            elif isinstance(v, (int, float)) and not isinstance(v, bool):
                v = str(v)
            elif not isinstance(v, str):
                return None, f"{felt} er ikke tekst"
        ud[felt] = v
    return ud, ""
