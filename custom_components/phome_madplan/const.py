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
CONF_MODULER = "moduler"  # valgfrie dele; fra = ude af prompt, rytme og panel (data bevares)
MODULER = ("basisvarer", "faste", "madpakker")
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
P_TAB = "tab_kg"
P_SLUT = "slutdato"
P_KCAL = "kcal"
P_START = "startdato"

# Hvilke beskeder en person kan få (vælges pr. person; standard: alle)
BESKEDER = ("plan", "loerdag", "lager", "butik", "vaegt")

# Dagligvarekæder hos Tjek (eTilbudsavis' offentlige aviser, ingen konto). Hentet 8/12-2026 fra /v2/dealers?country_id=DK (308 kæder;
# her alle dagligvarekæder med fysiske butikker + nemlig. Fravalgt: Coop.dk (kun net), Salling (stormagasin), fakta Tyskland.
# Fakta, Irma og Aldi findes ikke mere i Danmark (lukket/overtaget 2023). Kun til tilbudsaviserne – butikspåmindelsen bruger OpenStreetMap.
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
