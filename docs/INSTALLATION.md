# Installationsguide – PHome Madplan

Denne guide er skrevet af en AI-agent (Claude), der har bygget og installeret PHome Madplan. Den tager dig fra en tom Home Assistant
til en kørende madplan med familie, telefoner og påmindelser. Regn med 15–20 minutter.

**Indhold**

1. [Før du starter](#1-før-du-starter)
2. [Installér integrationen](#2-installér-integrationen)
3. [Sæt en AI op (Google Gemini, gratis)](#3-sæt-en-ai-op-google-gemini-gratis)
4. [Tilføj PHome Madplan](#4-tilføj-phome-madplan)
5. [Tilføj familien](#5-tilføj-familien)
6. [Den første madplan](#6-den-første-madplan)
7. [Telefoner og beskeder](#7-telefoner-og-beskeder)
8. [Påmindelse i butikken](#8-påmindelse-i-butikken)
9. [Kur (valgfri)](#9-kur-valgfri)
10. [Opvasketabs (valgfri)](#10-opvasketabs-valgfri)
11. [Lageret](#11-lageret)
12. [Stemme, sensorer og automationer](#12-stemme-sensorer-og-automationer)
13. [Sådan kører ugen](#13-sådan-kører-ugen)
14. [Fejlfinding](#14-fejlfinding)
15. [Afinstallation](#15-afinstallation)

---

## 1. Før du starter

Du skal bruge:

| | |
|---|---|
| **Home Assistant** | 2026.11 eller nyere (Home Assistant OS, Container eller Core). |
| **En AI** | En integration, der giver en *AI Task*-entitet (`ai_task.…`). Google Gemini er gratis og rigeligt (afsnit 3). |
| **Nøgler til tilbud** (valgfrit) | Gratis nøgler fra ShelfAtlas og/eller Prej (afsnit 4). REMA 1000 virker uden. |
| **Telefoner** (valgfrit) | Home Assistant-appen (Companion) på de telefoner, der skal have beskeder. |
| **HACS** (valgfrit) | Gør installation og opdateringer nemmere. |

Madplanen og opskrifterne er på dansk, og tilbuddene kommer fra danske butikker.

## 2. Installér integrationen

### Med HACS (anbefalet)

1. Åbn **HACS** i sidemenuen.
2. Tryk på **⋮** øverst til højre → **Brugerdefinerede repositories** (*Custom repositories*).
3. Skriv `https://github.com/Vuzeoc/phome-madplan`, vælg typen **Integration**, og tryk **Tilføj**.
4. Søg efter **PHome Madplan** i HACS, og tryk **Download**.
5. Genstart Home Assistant: **Indstillinger → System → ⏻ (øverst til højre) → Genstart Home Assistant**.

### Uden HACS

1. Hent den nyeste udgivelse under [Releases](https://github.com/Vuzeoc/phome-madplan/releases).
2. Kopiér mappen `custom_components/phome_madplan` til `/config/custom_components/phome_madplan` (fx med *File editor*,
   *Samba* eller *SSH*). Mappen skal indeholde `manifest.json`.
3. Genstart Home Assistant.

## 3. Sæt en AI op (Google Gemini, gratis)

PHome Madplan bruger Home Assistants *AI Task*. Den virker med enhver AI-integration, der giver en `ai_task`-entitet. Gemini er
gratis, og én madplan om ugen ligger langt under den gratis kvote. Det tager omkring 5 minutter.

1. Gå til [Google AI Studio](https://aistudio.google.com/apikey), og log ind med en Google-konto.
2. Tryk **Create API key**, og vælg at lave den i et **nyt projekt** (fx "Madplan"). Kopiér nøglen – den begynder med `AIza`.
3. I Home Assistant: **Indstillinger → Enheder og tjenester → Tilføj integration**, søg på **Google Generative AI** (*Google
   Gemini*), og indsæt nøglen.
4. Tjek, at der nu findes en entitet som `ai_task.google_ai_task` (**Indstillinger → Enheder og tjenester → Entiteter**, søg på
   `ai_task`).

> **Tip:** Den gratis kvote gælder pr. Google-projekt. Bruger I allerede Gemini til fx stemmestyring eller oplæsning, så giv
> madplanen sit eget projekt og sin egen nøgle, så de ikke deler kvote.

> **Tip:** Hold nøglen hemmelig – del den aldrig i et skærmbillede eller et forum. Du kan omdøbe AI-entiteten til fx
> "Gemini madplan", så den er let at finde.

### Hvor mange AI-kald bruger appen?

| Handling | AI-kald |
|---|---|
| Ugens madplan (søndag, eller **Lav ny plan nu**) | 1 – og 1 mere, hvis planen ligner sidste uge for meget |
| Svar på lørdagsspørgsmålet (fri tekst) | 1 |
| Lørdagsspørgsmålet med knapperne (*Alt blev lavet*, *Vælg det, vi sprang over*) | 0 |
| **Byt ret** (hvert forslag, også **Prøv et andet**) | 1 |
| **Én ret af det, vi har** | 1 |
| **Drop retten** | 1 |
| Byt dag, flyt retten, gæster, lager, indkøb, opvasketabs, påmindelser | 0 |

En almindelig uge bruger 2–5 kald. Den gratis kvote er begrænset pr. dag, men ligger langt over det. Er kvoten brugt op, siger
appen det og prøver selv igen hver hele time kl. 8–21. Googles daglige kvote nulstilles ved midnat amerikansk vestkysttid – det er
omkring kl. 9 dansk tid.

> Har du allerede en anden AI (OpenAI, Anthropic, Ollama …) med AI Task, kan du bruge den i stedet. OpenAI og Anthropic tager
> betaling pr. kald – se deres egne priser.

## 4. Tilføj PHome Madplan

**Indstillinger → Enheder og tjenester → Tilføj integration → PHome Madplan.**

| Felt | Hvad du vælger |
|---|---|
| **AI** | Din `ai_task`-entitet fra afsnit 3. |
| **Tilbudsaviser til madplanen** | De butikker, hvis ugetilbud planen bygges på – fx REMA 1000 og Lidl. Det påvirker **ikke** påmindelsen i butikken, som virker i alle dagligvarebutikker. |
| **Handle** | *Ét sted*: planen vælger hver uge den butik, hvis tilbud passer bedst. *Flere steder*: hver tilbudsvare købes, hvor den er billigst blandt de valgte butikker – vælg kun butikker, I gider køre til. |
| **Ekstra butik kun ved besparelse** | Kun ved *Flere steder*: en butik mere kommer kun med, når AI'en skønner, at den sparer mindst så mange kroner (standard 75). |
| **Portionsjustering** | 100 % = som anbefalet for alderen. Spiser I meget, så sæt den op. |
| **Maks tid for en ret** | Minutter i alt på hverdage (standard 45) og i weekenden (standard 60). |
| **Familiens favoritretter** | Valgfri fri tekst, fx *"Vi elsker thaimad og pizza – brug 1-2 af dem om ugen"*. |
| **Moduler** | Basisvarer, morgenmad og frokost, madpakker (afsnit 11). |
| **Nøgle til ShelfAtlas / Prej** | Valgfri – se nedenfor. |
| **Prøvetilstand** | Slået til som standard: madplanen laves, men der sendes **ingen** beskeder. Slå den fra, når I er klar. |
| **Opvasker** | Valgfri sektion – se afsnit 10. Lad den være lukket, hvis I ikke vil bruge den. |

Alt kan ændres senere under **PHome Madplan → ⚙ Konfigurér**.

### Nøgler til tilbuddene (gratis)

Tilbuddene hentes med jeres egne gratis nøgler. Hver husstand har sin egen, og den gemmes kun i jeres Home Assistant.

| Kilde | Butikker | Sådan får du nøglen |
|---|---|---|
| **ShelfAtlas** | REMA 1000, Lidl, Netto, Bilka, føtex, MENY, SPAR, Løvbjerg, ABC Lavpris m.fl. | Opret en gratis konto på [shelfatlas.com](https://shelfatlas.com/pricing) (1.000 kald om måneden, personlig brug). Nøglen begynder med `sa_live_`. |
| **Prej** | 365discount, Kvickly, SuperBrugsen, Brugsen, nemlig – og de fleste andre kæder, hvis I ikke har en ShelfAtlas-nøgle | Tryk *Få gratis nøgle* på [prej.dk/api](https://prej.dk/api) (25 kald om dagen). Nøglen begynder med `prej_`. |

Indsæt nøglerne under **⚙ Konfigurér**. Med begge nøgler er der en reserve: Svarer den ene kilde ikke, eller har den ingen tilbud,
prøves den anden. **REMA 1000** virker også helt uden nøgle (fra REMA's egen app). Uden nøgler laves madplanen uden tilbud.

Hver butik hentes højst én gang om dagen, så kvoterne rækker langt. Panelet viser, hvor tilbuddene kommer fra.

> **Tip:** Hold nøglerne hemmelige – del dem aldrig i et skærmbillede eller et forum.

Efter opsætningen dukker **Madplan** op i sidemenuen, og der findes tre lister: `todo.phome_madplan` (retter),
`todo.phome_indkobsliste` og `todo.phome_lager`.

## 5. Tilføj familien

På PHome Madplans side: **Tilføj person** – én gang pr. familiemedlem (også børn).

| Felt | Forklaring |
|---|---|
| **Fornavn** | Bruges i opskrifterne ("Mads får en hel portion"). |
| **Fødselsdato** | Skriv datoen med tal, fx `12032016` eller `12-03-2016`. Bruges til portionen, så den vokser med børnene. AI'en får kun alderen. |
| **Madpakker om ugen** | Valgfri: antal madpakker (fx 5). Bruges, når modulet *Madpakker* er slået til. |
| **Telefon til beskeder** | Valgfri: `notify.mobile_app_…` for personens telefon (afsnit 7). |
| **Person** | Valgfri: personens `person.…` – kræves til påmindelsen i butikken (afsnit 8). |
| **Beskeder** | Hvilke beskeder personen vil have: madplan, lørdagsspørgsmål, lager, butik, vægt. |
| **Portion** | Valgfri: tom = efter alder (fx 6 år ≈ 0,62). Sæt den selv for den mindste, hvis det passer bedre. |
| **På kur** | Kun voksne. Viser vægt- og kaloriesiderne for personen (afsnit 9). |

Alt kan rettes senere med **⋮ → Ret person**.

## 6. Den første madplan

Du behøver ikke vente til søndag. **Ti minutter efter**, at den sidste person er tilføjet, laver PHome Madplan selv den første
plan:

- **Midt i ugen** planlægges kun dagene fra **i dag til søndag** – efter kl. 17 fra i morgen (aftensmaden er jo spist).
- Fra næste søndag kl. 7 laves der en hel uge (mandag–søndag) hver uge.

Vil du ikke vente: **Madplan → Ugeplan → Lav ny plan nu**.

Planen tager typisk 20–60 sekunder. Derefter er alle fanerne fyldt ud:

![Ugeplan](billeder/ugeplan.png)

## 7. Telefoner og beskeder

1. Installér **Home Assistant-appen** på telefonen, og log ind. Telefonen dukker op som en enhed, og der kommer en tjeneste som
   `notify.mobile_app_<telefonens_navn>`.
2. Vælg den under personen (**Ret person → Telefon til beskeder**).
3. Slå **Prøvetilstand** fra under **Konfigurér**, når I vil have beskederne.

Beskederne er:

| Besked | Hvornår |
|---|---|
| Ny madplan klar | Når planen er lavet (søndag kl. 7, eller når I laver den). |
| Lørdagsspørgsmålet | Lørdag kl. 19: hvilke retter blev ikke lavet? Tryk *Alt blev lavet*, *Vælg det, vi sprang over* eller skriv et svar. |
| Påmindelse om at krydse af | Hver time kl. 8–21, hvis planen venter på svar. |
| Tag kød op | Kl. 19 dagen før (eller 2 dage før), når en ret bruger noget fra fryseren. |
| Påmindelse i butikken | Når man har stået i en dagligvarebutik i 3 minutter (afsnit 8). |
| Vejning | Kun for personer på kur. |

## 8. Påmindelse i butikken

Står en person i **3 minutter** i en dagligvarebutik – supermarked, købmand eller kiosk, i hele Danmark – får **kun den person**
en besked med det, der mangler på indkøbslisten. Handler I sammen, får I den begge. Kører man bare forbi, sker der ingenting.

Det kræver:

- **Person** og **Telefon** er valgt under personen, og **Påmindelse i butikken** er krydset af under **Beskeder**.
- Home Assistant-appen må bruge placeringen (Android: *Tillad hele tiden*; iPhone: *Altid*), så `person.…` får GPS-koordinater.

Butikkerne hentes fra OpenStreetMap område for område (ca. 10 × 10 km) første gang, en telefon er i området, og huskes en måned.
Butikkerne omkring jeres hjem kan ses under **Madplan → Indkøb → Påmindelse i butikken**.

## 9. Kur (valgfri)

Krydser du **På kur** af for en voksen, kommer to ekstra trin:

1. **Kur** – nuværende vægt, højde, køn, hvor meget du vil tabe, hvornår du vil være færdig og hvor aktiv du er.
2. **Kalorier om dagen** – et vejledende forslag regnet ud fra dine tal (Mifflin-St Jeor). Du kan skrive et andet tal.

Madplanen giver så personen en afvejet portion (kcal og protein), mens resten af familien deler retten. Under **Vægt og kost**
skriver du dine vejninger og kan bruge hyggeberegneren.

![Vægt og kost](billeder/vaegt.png)

> Kalorietallet er et vejledende estimat og ikke rådgivning. Det gælder ikke ved graviditet eller amning. Ved sygdom eller medicin:
> tal med din læge.

## 10. Opvasketabs (valgfri)

Har din opvasker en integration i Home Assistant (fx Home Connect for Bosch/Siemens), kan PHome Madplan holde styr på tabs:

1. **PHome Madplan → ⚙ Konfigurér → Opvasker**.
2. **Opvaskerens tilstand**: den entitet, der står på `run`, `running` eller `on`, mens den vasker (Home Connect:
   *Driftstilstand*, fx `sensor.<navn>_operation_state`).
3. **Tabs pr. pakke** (fx 40) og **Sæt på indkøbslisten ved** (fx 10).
4. Skriv, hvor mange I har, under **Madplan → Lager → Husholdning → Opvasketabs → Ret**.

Hver vask på mindst 25 minutter tæller én ned (skyl tæller ikke). Ved grænsen kommer *Opvasketabs* på indkøbslisten. Krydser
du den af i Madplan, spørger den, hvor mange du købte. Lader du feltet stå tomt, findes funktionen slet ikke.

## 11. Lageret og basisvarer

Under **Madplan → Lager** står øverst **Tag op i aften** og **Brug snart**, derefter søgefelt, **Tilføj vare** og fanerne
Alle · Fryser · Køleskab · Skab · Basisvarer. Tryk **Tilføj vare** på en fane, så er placeringen valgt på forhånd:

- **Fryser** – navn, antal pakker, mængde pr. pakke og optøning (1 eller 2 døgn, eller "steges frosne"). Flere pakker gemmes hver
  for sig, men vises samlet (fx *Hakket svinekød · 2 pakker à 500 g · 1 reserveret til torsdag*). **Vis pakker** viser hver pakke med
  **Tag op** og **Ret** (navn, mængde, placering). Madplanen reserverer pakkerne til ugens retter og minder jer om at tage dem op – byttes
  en dag eller en ret, følger reservationen med.
- **Køleskab og skab** – navn, mængde og evt. udløbsdato, så varen planlægges før den udløber.

![Lager](billeder/lager.png)

### Basisvarer – jeres køkken

Basisvarer er det, I normalt har: salt, krydderier, saucer, olie, bouillon, tørvarer, dåser, bagevarer og nødder. De tælles ikke –
de *forventes* hjemme. Vælg dem fra kataloget under **Lager → Basisvarer** (intet er valgt på forhånd), eller tilføj egne med
**Tilføj vare → Basisvare**.

- Madplanen **bruger dem aktivt**: AI'en foretrækker retter, der passer til det, I har (fx østerssauce og jasminris til kylling og
  broccoli på tilbud), men presser aldrig en vare ind bare for at bruge den. Opskriften viser *Bruger fra jeres køkken: …*.
- Basisvarer står i opskriften med mængde (*2 tsk paprika · Forventes hjemme*), men kommer ikke på indkøbslisten.
- **Løbet tør** sætter varen på indkøbslisten (én gang, også fra flere telefoner). Krydses den af som købt, er den hjemme igen.
  **Fyldt op** gør det samme direkte.
- Varianter er forskellige varer: østerssauce, fiskesauce og sojasauce dækker ikke hinanden.
- Indtil I vælger noget, regner madplanen med salt, peber og olie.
- **Allergier:** et varenavn garanterer ikke, at produktet passer – tjek altid varedeklarationen.

![Basisvarer](billeder/basisvarer.png)

### Moduler: morgenmad, frokost og madpakker

Under **PHome Madplan → ⚙ Konfigurér → Moduler** vælger I, hvad I vil bruge: *Basisvarer*, *Morgenmad og frokost* og *Madpakker*.
Slår I et modul fra, forsvinder det fra madplanen og panelet – det, I har skrevet ind, gemmes.

- **Morgenmad og frokost** – fanen af samme navn under Lager. Vælg de varer, I køber fast (brød, pålæg, mejeri, morgenmad, frugt),
  og en rytme pr. vare: hver uge, hver 2.–8. uge eller kun ved *Løbet tør*. Søndag kommer de varer, der efter rytmen slipper op i
  den kommende uge, selv på indkøbslisten. Har I stadig varen, så slet den fra listen – så venter den en rytme mere. Køber I den,
  starter rytmen forfra. Aftensmaden regner aldrig med de faste varer.
- **Madpakker** – sæt *Madpakker om ugen* på personen (afsnit 5). AI'en laver madpakker til hverdagene i planen efter
  madpakkehånden (brød, protein, grønt, frugt, lidt ost eller fedt) og bruger gerne rester fra aftensmaden. Faste varer købes ikke
  igen; resten kommer på indkøbslisten, og samme vare lægges sammen med aftensmadens. Madpakken vises i ugeplanen og som
  *Madpakke i morgen*. Fridage og ferier trækkes ikke fra (et fast antal om ugen).

**Feedback på retter:** I opskriften kan I trykke *Lav igen*, *Familiefavorit*, *For kedelig*, *For lang tid* eller *Børnene kunne
lide den*. AI'en bruger det i de næste planer (tryk igen for at fjerne det). En familiefavorit kan komme igen efter to uger.

## 12. Stemme, sensorer og automationer

- **Assist**: "Hvad skal vi have i aften?" og "Hvad skal vi have i morgen?" (dansk). Slået fra i prøvetilstand.
- **Sensorer**: `sensor.phome_i_aften`, `sensor.phome_i_morgen`, `sensor.phome_madplan_status`, `sensor.vaegt_<navn>` (kur)
  og `sensor.phome_opvasketabs` (opvasker).
- **Lister**: de tre `todo.phome_…`-lister kan bruges i dashboards, af andre assistenter og i automationer.
- **Tjenester**: `phome_madplan.lav_plan`, `byt_dage`, `foreslaa_ret`, `en_ret`, `lager_tilfoej`, `tabs_koebt` m.fl. (se
  **Udviklerværktøjer → Handlinger**).

## 13. Sådan kører ugen

| Hvornår | Hvad sker der |
|---|---|
| **Søndag kl. 7** | Ugens plan (mandag–søndag) og indkøbslisten laves. Er sidste uges retter ikke krydset af, venter den på svar. |
| **Hver dag kl. 19** | Påmindelse om at tage kød op til i morgen. Pakker til retter, der er lavet, krydses af. |
| **Lørdag kl. 19** | Hvilke retter blev ikke lavet? Svaret tages med i næste uges plan. |
| **Mandag kl. 0.05** | "Næste søndag" bliver til "Søndag". |
| **Når I handler** | Påmindelse i butikken. |

Venter søndagens plan på svar, laves den, så snart retterne er krydset af som *lavet* i Madplan, eller lørdagsspørgsmålet er
besvaret.

### Styr næste plan

Under **Madplan → Ugeplan → Næste plan**:

- **Dage uden aftensmad** – tryk på en dag og vælg *Ingen aftensmad*, *Spiser ude*, *Finder selv* eller *Rester*. Planen springer
  dagen over.
- **Lås op til 3 varer**, fx *spinat, feta* – de bruges i næste plan.
- **Spar-uge** – de samme friske varer bruges i flere retter, så der købes mindre.

Valgene gælder den næste plan.

### Når aftensmaden ikke bliver til noget

Under **I aften** kan retten **flyttes** til en anden dag eller **droppes**. Ved *Drop retten* kan I vælge at spise rester i stedet,
og AI'en foreslår, hvad de købte varer kan bruges til. Det, I ikke har købt endnu, fjernes fra indkøbslisten, og pakker fra
fryseren frigives.

## 14. Fejlfinding

| Problem | Løsning |
|---|---|
| **Madplan vises ikke i sidemenuen** | Genstart Home Assistant efter installationen, og genindlæs browseren (Ctrl+F5). |
| **"Madplanen kunne ikke laves"** | AI'en svarede ikke helt. Den prøver selv igen hver time kl. 8–21. Tjek AI-integrationen og kvoten. |
| **Ingen tilbudspriser** | Er der en nøgle til butikkens kilde (afsnit 4)? Panelet skriver, hvilke butikker der mangler en nøgle. Ellers svarer kilden ikke lige nu – så bruges gårsdagens tilbud, og der prøves igen i morgen. |
| **Ingen påmindelse i butikken** | Tjek at *Person* og *Telefon* er valgt, at *Påmindelse i butikken* er krydset af, og at appen må bruge placeringen hele tiden. |
| **Ingen beskeder overhovedet** | Er **Prøvetilstand** stadig slået til? |
| **Gamle udgave af panelet** | Genindlæs siden (Ctrl+F5) efter en opdatering. |

Log: **Indstillinger → System → Logfiler**, søg på `phome_madplan`.

## 15. Afinstallation

1. **Indstillinger → Enheder og tjenester → PHome Madplan → ⋮ → Slet**. Lister, sensorer og sidepanel forsvinder.
2. Fjern den i HACS (eller slet mappen `custom_components/phome_madplan`), og genstart.
