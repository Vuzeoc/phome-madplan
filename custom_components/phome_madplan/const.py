"""Faste værdier for PHome Madplan (ingen HA-import, så testene kan læse dem direkte)."""

DOMAIN = "phome_madplan"

# Opsætningens felter
CONF_AI = "ai_task"
CONF_BUTIKKER = "butikker"
CONF_JUSTERING = "justering"
CONF_OPVASKER = "opvasker"  # valgfri: {entitet, pakke, graense} – uden entitet findes opvasketabs-delen ikke
OPV_ENTITET, OPV_PAKKE, OPV_GRAENSE = "entitet", "pakke", "graense"
TABS_MAERKE = "AUTO-TABS"  # beskrivelsen på indkøbslistens "Opvasketabs" (samme som den gamle YAML)
VASK_MIN_S = 25 * 60  # en vask bruger én tab; skyl (~16 min) bruger ingen
CONF_FAVORITTER = "favoritter"  # fri tekst til AI'en: retter familien godt kan lide
CONF_SPISER_IKKE = "spiser_ikke"  # fri tekst: det familien ikke spiser (fx rødkål) – kommer aldrig med
CONF_ALLERGIER = "allergier"  # fri tekst, kommasepareret: AI'en må aldrig bruge dem; står et ord alligevel i planen → besked
CONF_HANDEL = "handel"  # "et": én butik om ugen (billigst samlet); "flere": hver vare dér, hvor den er billigst
CONF_SPAR_GRAENSE = "spar_graense"  # flere steder: en butik mere kun, når AI'en skønner, den sparer mindst så mange kr
STANDARD_SPAR = 75
CONF_BUTIK_KM = "butik_km"  # påmindelse i butikken kun så langt hjemmefra (0 = overalt) – sommerhus: sæt højere
STANDARD_BUTIK_KM = 30
CONF_SHELFATLAS = "shelfatlas_noegle"  # husstandens egen gratis nøgle (ugens tilbud); reserve for Tjek
CONF_PREJ = "prej_noegle"
CONF_TJEK = "tjek"  # "Benyt Tjek": tilbud fra Tjeks åbne MCP-server, til ved ny opsætning (sender hjemmets omtrentlige placering)
CONF_TID_HVERDAG = "tid_hverdag"  # maks minutter for en ret mandag–fredag
CONF_TID_WEEKEND = "tid_weekend"  # maks minutter lørdag og søndag
STANDARD_TID = (45, 150)  # weekend: en flæskesteg skal kunne nås (14/12; før 60)
CONF_MODULER = "moduler"  # valgfrie dele; fra = ude af prompt, rytme og panel (data bevares)
MODULER = ("basisvarer", "faste", "madpakker", "hvem")
STANDARD_MODULER = ("basisvarer",)  # opsætninger fra før modulerne: som i dag
CONF_SKYGGE = "skygge"  # True: regner og skriver i egne lister, men sender ingen beskeder

# En person (subentry)
SUB_PERSON = "person"
P_NAVN = "navn"
P_FOEDT = "foedt"
P_NOTIFY = "notify"
P_PERSON = "person_entity"
P_KUR = "kur"
P_VAEGT = "vaegt"
P_HOEJDE = "hoejde"
P_KOEN = "koen"
P_AKTIVITET = "aktivitet"
P_PORTION = "portion"
P_MADPAKKER = "madpakker"  # valgfri: madpakker om ugen (0-7) – bruges kun, når modulet madpakker er slået til
P_BESKEDER = "beskeder"
P_FRAVAER = "fravaer"  # valgfri: ugedage (uge.NOEGLER), personen ikke spiser aftensmad med
P_FRAVAER_UGER = "fravaer_uger"  # hver N. uge (1 = hver uge)
P_FRAVAER_START = "fravaer_start"  # første dag i en periode – kun nødvendig ved hver 2.–4. uge
P_KALENDER = "kalender"  # valgfri: personens kalender – begivenheder kl. 18 = spiser ikke med
P_KALENDER_ORD = "kalender_ord"  # valgfrit nøgleord: kun begivenheder med ordet i titlen tæller
HVEM_FELTER = (P_FRAVAER, P_FRAVAER_UGER, P_FRAVAER_START, P_KALENDER, P_KALENDER_ORD)  # modulet Hvem spiser med
P_TAB = "tab_kg"
P_SLUT = "slutdato"
P_KCAL = "kcal"
P_START = "startdato"

# Hvilke beskeder en person kan få (vælges pr. person; standard: alle)
BESKEDER = ("plan", "loerdag", "lager", "butik", "vaegt")

# Dagligvarekæder. Nøglerne er de gamle Tjek-id'er (de står i brugernes opsætning); tilbud.KILDER siger, hvor tilbuddene hentes. Listen fra 8/12-2026 (308 kæder;
# her alle dagligvarekæder med fysiske butikker + nemlig. Fravalgt: Coop.dk (kun net), Salling (stormagasin), fakta Tyskland.
# Fakta, Irma og Aldi findes ikke mere i Danmark (lukket/overtaget 2023). Kun til tilbuddene – butikspåmindelsen bruger OpenStreetMap.
BUTIKKER = {
    "11deC": "REMA 1000",
    "71c90": "Lidl",
    "9ba51": "Netto",
    "93f13": "Bilka",
    "c1edq": "Kvickly",
    "0b1e8": "SuperBrugsen",
    "d311fg": "Brugsen",
    "DWZE1w": "365discount",
    "267e1m": "MENY",
    "88ddE": "SPAR",
    "7Rwpw5": "nemlig",
    "bdf5A": "føtex",
    "65caN": "Løvbjerg",
    "603dfL": "Min Købmand",
    "70d42L": "ABC Lavpris",
    "f6f54": "LET-KØB",
}
