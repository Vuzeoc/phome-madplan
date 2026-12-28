# Installationsguide – PHome Madplan

Denne guide er skrevet af en AI-agent (Claude), der har bygget og installeret PHome Madplan. Den tager dig fra en tom Home Assistant
til en kørende madplan med familie, telefoner og påmindelser. Regn med 15–20 minutter.

**Kort fortalt – det skal du igennem:**

1. Hent PHome Madplan i **Marketplace**, og genstart (afsnit 2).
2. Sæt **Google Gemini** op med en gratis nøgle fra [Google AI Studio](https://aistudio.google.com/apikey) (afsnit 3).
3. **Tilføj integration → PHome Madplan**: vælg AI og butikker (afsnit 4). Tilbuddene kræver ingen nøgle.
4. **Tilføj person** for hvert familiemedlem (afsnit 5). Ti minutter efter kommer den første madplan (afsnit 6).

Hvert trin har billeder, hvor det, du skal trykke på, er markeret med rødt.

**Her får du nøglerne (alle gratis – kun den til AI'en er nødvendig):**

| Nøgle | Hent den her | Begynder med | Sættes ind |
|---|---|---|---|
| Google Gemini (AI) | [aistudio.google.com/apikey](https://aistudio.google.com/apikey) → *Create API key* | `AIza` | Google Gemini-integrationen (afsnit 3) |
| ShelfAtlas (tilbud, valgfri) | [shelfatlas.com/pricing](https://shelfatlas.com/pricing) → opret gratis konto | `sa_live_` | PHome Madplan → ⚙ → *Nøgle til ShelfAtlas* (afsnit 4) |
| Prej (tilbud, valgfri) | [prej.dk/api](https://prej.dk/api) → *Få gratis nøgle* | `prej_` | PHome Madplan → ⚙ → *Nøgle til Prej* (afsnit 4) |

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
| **Nøgler til tilbud** (valgfrit) | Tilbuddene virker uden nøgle. Gratis nøgler fra ShelfAtlas og/eller Prej kan bruges som reserve (afsnit 4). |
| **Telefoner** (valgfrit) | Home Assistant-appen (Companion) på de telefoner, der skal have beskeder. |
| **HACS** (valgfrit) | Gør installation og opdateringer nemmere. |

Madplanen og opskrifterne er på dansk, og tilbuddene kommer fra danske butikker.

## 2. Installér integrationen

### Med Marketplace (anbefalet)

![Indstillinger: Marketplace og Enheder & tjenester](billeder/guide/01-indstillinger.png)

1. Gå til **Indstillinger → Marketplace** (①). Du skal bruge **Enheder & tjenester** (②) senere.
2. Tryk **Tilføj fra link** øverst til højre.

![Tilføj fra et GitHub-link](billeder/guide/02-tilfoej-fra-link.png)

3. Indsæt `https://github.com/Vuzeoc/phome-madplan` i feltet (②), og tryk **Tilføj** (③). Første gang beder Home Assistant dig
   om at forbinde til GitHub – det kræver en gratis GitHub-konto.
4. Åbn **PHome Madplan** i listen, og tryk **Download**.
5. Genstart Home Assistant: **Indstillinger → System → ⏻ (øverst til højre) → Genstart Home Assistant**.

> **Har du HACS i stedet?** **HACS → ⋮ → Brugerdefinerede repositories**, indsæt samme link, vælg typen **Integration**, tryk
> **Tilføj**, og download **PHome Madplan**. Genstart bagefter.

### Uden Marketplace

1. Hent den nyeste udgivelse under [Releases](https://github.com/Vuzeoc/phome-madplan/releases).
2. Kopiér mappen `custom_components/phome_madplan` til `/config/custom_components/phome_madplan` (fx med *File editor*,
   *Samba* eller *SSH*). Mappen skal indeholde `manifest.json`.
3. Genstart Home Assistant.

## 3. Sæt en AI op (Google Gemini, gratis)

PHome Madplan bruger Home Assistants *AI Task* og virker med enhver AI-integration, der giver en `ai_task`-entitet. Gemini er
gratis, og én madplan om ugen ligger langt under den gratis kvote. Det tager omkring 5 minutter.

**Hent nøglen hos Google**

1. Gå til [Google AI Studio](https://aistudio.google.com/apikey), og log ind med en Google-konto.
2. Tryk **Create API key**, og vælg at lave den i et **nyt projekt** (fx "Madplan"). Kopiér nøglen – den begynder med `AIza`.

**Sæt den ind i Home Assistant**

3. **Indstillinger → Enheder & tjenester → Tilføj integration** (knappen nederst til højre). Søg på **Gemini**, og vælg
   **Google Gemini**.

![Søg efter Google Gemini](billeder/guide/03-gemini-soeg.png)

4. Indsæt nøglen fra [Google AI Studio](https://aistudio.google.com/apikey) i feltet **API-nøgle** (②), og tryk **Indsend**. Linket *her* (①) fører også til Googles side med nøglen.

![Google Geminis nøglefelt](billeder/guide/04-gemini-noegle.png)

5. Nu findes der en AI, der hedder **Google AI Task**. Den vælger du i næste afsnit.

> **Tip:** Den gratis kvote gælder pr. Google-projekt. Bruger I allerede Gemini til fx stemmestyring eller oplæsning, så giv
> madplanen sit eget projekt og sin egen nøgle, så de ikke deler kvote.

> **Tip:** Hold nøglen hemmelig – del den aldrig i et skærmbillede eller et forum.

### Hvor mange AI-kald bruger appen?

| Handling | AI-kald |
|---|---|
| Ugens madplan (søndag, eller **Lav ny plan nu**) | 1 – og 1 mere, hvis planen ligner sidste uge for meget eller ikke er hel, og 1 mere, hvis nogle af opskrifterne mangler krydderi, sovs eller forklaring |
| Svar på lørdagsspørgsmålet (fri tekst) | 1 |
| Lørdagsspørgsmålet med knapperne (*Alt blev lavet*, *Ingen blev lavet*, eller valgt i panelet) | 0 |
| **Byt ret** (hvert forslag, også **Prøv et andet**) | 1 |
| **Ret retten** (fx *uden rødkål* – samme ret, kun ændringen; hvert forsøg) | 1 |
| **Én ret af det, vi har** | 1 |
| **Drop retten** | 1 |
| Byt dag, flyt retten, gæster, lager, indkøb, opvasketabs, påmindelser | 0 |

En almindelig uge bruger 2–6 kald. Den gratis kvote er begrænset pr. dag, men ligger langt over det. Er kvoten brugt op, siger
appen det og prøver selv igen hver hele time kl. 8–21. Googles daglige kvote nulstilles ved midnat amerikansk vestkysttid – det er
omkring kl. 9 dansk tid.

> Har du allerede en anden AI (OpenAI, Anthropic, Ollama …) med AI Task, kan du bruge den i stedet. OpenAI og Anthropic tager
> betaling pr. kald – se deres egne priser.

## 4. Tilføj PHome Madplan

### Tilbuddene

Tilbuddene hentes fra **eTilbudsavis** (Tjek) og kræver ingen nøgle. Det styres af kontakten **Benyt Tjek**, som er slået til ved en
ny opsætning. Tilbuddene er lokale, så hjemmets placering, afrundet til ca. 10 km, sendes med. Der hentes
madvarer, drikke, snacks og husholdning – ikke tøj, elektronik og lignende.

> **Har I opdateret fra en version før 0.2.13?** Så er jeres valg ikke ændret. Slå **Benyt Tjek** til under ⚙ *Konfigurér*.

ABC Lavpris gav ingen tilbud fra eTilbudsavis, da det blev prøvet i december 2026. Her skal der en ShelfAtlas-nøgle til.

### Nøgler som reserve (valgfrit)

Med en gratis nøgle fra ShelfAtlas eller Prej er der en reserve, hvis eTilbudsavis ikke svarer. Hver husstand har sin egen nøgle,
og den gemmes kun i jeres Home Assistant. Nøglerne kan også sættes ind senere under ⚙ *Konfigurér*.

| Kilde | Butikker | Sådan får du nøglen |
|---|---|---|
| **ShelfAtlas** | REMA 1000, Lidl, Netto, Bilka, føtex, MENY, SPAR, Løvbjerg, ABC Lavpris m.fl. | Opret en gratis konto på [shelfatlas.com](https://shelfatlas.com/pricing) (1.000 kald om måneden, personlig brug). Nøglen begynder med `sa_live_`. |
| **Prej** | 365discount, Kvickly, SuperBrugsen, Brugsen, nemlig – og også Lidl, Netto, Bilka, føtex, MENY og SPAR (se tabellen nedenfor) | Tryk *Få gratis nøgle* på [prej.dk/api](https://prej.dk/api) (25 kald om dagen). Nøglen begynder med `prej_`. |

**Hvilken nøgle dækker hvilken butik?** eTilbudsavis spørges først, når *Benyt Tjek* er slået til. Svarer den ikke, eller er den tom, prøves kilderne her:

| Butik | Med ShelfAtlas-nøgle | Med Prej-nøgle | Uden nøgle og uden *Benyt Tjek* |
|---|---|---|---|
| REMA 1000 | ✔ (først) | ✔ | ✔ (REMA's egen app) |
| Lidl, Netto, Bilka, føtex, MENY, SPAR, Min Købmand | ✔ (først) | ✔ | – |
| Kvickly, SuperBrugsen | ✔ | ✔ (først) | – |
| Brugsen, 365discount, nemlig | – | ✔ | – |
| Løvbjerg, ABC Lavpris, Let-Køb | ✔ | – | – |

Har I kun **én** nøgle, så tag **ShelfAtlas**, hvis I mest handler i Lidl, Netto, Bilka, føtex, MENY eller SPAR, og **Prej**, hvis I
mest handler i Coop-butikkerne (Kvickly, SuperBrugsen, Brugsen, 365discount). Netto har kun få tilbud hos begge kilder lige nu.

Med begge nøgler er der en reserve: Svarer den ene kilde ikke, eller har den ingen tilbud, prøves den anden. Hver butik hentes højst
én gang om dagen, så kvoterne rækker langt. Uden nøgler og med *Benyt Tjek* slået fra laves madplanen uden tilbud (undtagen REMA 1000).

> **Tip:** Hold nøglerne hemmelige – del dem aldrig i et skærmbillede eller et forum.

### Opsætningen

1. **Indstillinger → Enheder & tjenester → Tilføj integration**. Søg på **PHome**, og vælg **PHome Madplan**.

![Søg efter PHome Madplan](billeder/guide/05-tilfoej-phome.png)

2. Udfyld vinduet. Numrene passer til billederne:

![Opsætning, første halvdel](billeder/guide/06-opsaetning-top.png)

| | Felt | Hvad du gør |
|---|---|---|
| ① | **AI** | Vælg **Google AI Task** fra afsnit 3 (eller din egen AI). |
| ② | **Tilbudsaviser til madplanen** | Tryk **+ Tilføj** og vælg de butikker, hvis ugetilbud planen skal bygges på – fx REMA 1000 og Lidl. Det påvirker **ikke** påmindelsen i butikken, som virker i alle dagligvarebutikker. |
| ③ | **Nøgle til ShelfAtlas / Nøgle til Prej** | Indsæt nøglerne fra [shelfatlas.com](https://shelfatlas.com/pricing) og [prej.dk/api](https://prej.dk/api), hvis I vil have en reserve. Felterne må gerne stå tomme. |
| | **Benyt Tjek** | Lige under nøglerne. Er den slået til, hentes tilbuddene fra eTilbudsavis uden nøgle. |

![Vælg AI](billeder/guide/08-vaelg-ai.png)

![Opsætning, anden halvdel](billeder/guide/07-opsaetning-bund.png)

| | Felt | Hvad du gør |
|---|---|---|
| ④ | **Prøvetilstand** | Slået til som standard: madplanen laves, men der sendes **ingen** beskeder. Lad den være slået til, til I er klar. |
| ⑤ | **Indsend** | Tryk – så er PHome Madplan sat op. |

De andre felter kan stå, som de er:

| Felt | Hvad det gør |
|---|---|
| **Handle** | *Ét sted*: planen vælger hver uge den butik, hvis tilbud passer bedst. *Flere steder*: hver tilbudsvare købes, hvor den er billigst blandt de valgte butikker – vælg kun butikker, I gider køre til. |
| **Ekstra butik kun ved besparelse** | Kun ved *Flere steder*: en butik mere kommer kun med, når AI'en skønner, at den sparer mindst så mange kroner (standard 75). |
| **Påmindelse i butikken: højst så langt hjemmefra** | Beskeden i butikken kommer kun inden for denne afstand af hjemmet (standard 30 km), så ture ikke giver beskeder. Har I sommerhus, så sæt den højere. 0 = overalt. |
| **Portionsjustering** | 100 % = som anbefalet for alderen. Spiser I meget, så sæt den op. |
| **Familiens favoritretter** | Valgfri fri tekst, fx *"Vi elsker thaimad og pizza – brug 1-2 af dem om ugen"*. |
| **Det spiser vi ikke** | Valgfri, fx *"rødkål, svampe, lever"*. Kommer aldrig med i retterne. |
| **Allergier** | Valgfri, adskilt med komma, fx *"nødder, skaldyr"*. AI'en må aldrig bruge dem. Står et af ordene alligevel i en ny plan, får I beskeden *Madplan · allergi*. Appen finder kun ordene, som I har skrevet dem (skriver I "skaldyr", fanges "rejer" ikke) – læs altid selv varedeklarationen. |
| **Maks tid for en ret** | Minutter i alt på hverdage (standard 45) og i weekenden (standard 150, så der er tid til fx en flæskesteg). |
| **Moduler** | Basisvarer, morgenmad og frokost, madpakker, hvem spiser med (afsnit 11). |
| **Opvasker** | Valgfri sektion – se afsnit 10. Lad den være lukket, hvis I ikke vil bruge den. |

### Ret indstillingerne senere – fx sæt en nøgle ind

Alt fra opsætningen kan ændres senere. Gå til **Indstillinger → Enheder & tjenester → PHome Madplan**:

![PHome Madplans side](billeder/guide/09-integrationsside.png)

| | Knap | Hvad den gør |
|---|---|---|
| ① | **⚙ ud for PHome Madplan** (*Konfigurér*) | Åbner det samme vindue som opsætningen: AI, butikker, **nøgler**, tider, moduler, prøvetilstand. |
| ② | **Tilføj person** | Tilføjer et familiemedlem (afsnit 5). |
| ③ | **⚙ ud for en person** | Retter personen. |
| ④ | **Madplan** i sidemenuen | Selve madplanen. |

Nøglerne sættes ind i de to felter midt i vinduet. Tryk **Indsend** nederst bagefter:

![Nøglefelterne](billeder/guide/10-noegler.png)

① er ShelfAtlas-nøglen (`sa_live_…`, hentes på [shelfatlas.com](https://shelfatlas.com/pricing)), og ② er Prej-nøglen (`prej_…`, hentes på [prej.dk/api](https://prej.dk/api)). Tryk på øjet for at se, at nøglen er sat rigtigt ind. Næste
madplan bruger tilbuddene. Panelet viser, hvor tilbuddene kommer fra.

Efter opsætningen dukker **Madplan** op i sidemenuen, og der findes tre lister: `todo.phome_madplan` (retter),
`todo.phome_indkobsliste` og `todo.phome_lager`.

## 5. Tilføj familien

Tryk **Tilføj person** (② på billedet ovenfor) – én gang pr. familiemedlem, også børn.

![Tilføj person](billeder/guide/11-tilfoej-person.png)

| | Felt | Forklaring |
|---|---|---|
| ① | **Fornavn** | Bruges i opskrifterne ("Mads får en hel portion"). |
| ② | **Fødselsdato** | Skriv datoen med tal, fx `12032016` eller `12-03-2016`. Bruges til portionen, så den vokser med børnene. AI'en får kun alderen. |
| ③ | **Telefon til beskeder** | Valgfri: personens telefon (`notify.mobile_app_…`, afsnit 7). |
| ④ | **Person** | Valgfri: personens `person.…` – kræves til påmindelsen i butikken (afsnit 8). |
| | **Beskeder** | Hvilke beskeder personen vil have: madplan, lørdagsspørgsmål, lager, butik, vægt. |
| | **Madpakker om ugen** | Valgfri: antal madpakker (fx 5). Bruges, når modulet *Madpakker* er slået til. |
| | **Spiser ikke med**, **Hver … uge**, **Første dag i en periode**, **Kalender**, **Nøgleord** | Vises kun med modulet *Hvem spiser med* (afsnit 11). |
| | **Portion** | Valgfri: tom = efter alder (fx 6 år ≈ 0,62). Sæt den selv for den mindste, hvis det passer bedre. |
| | **På kur** | Kun voksne. Viser vægt- og kaloriesiderne for personen (afsnit 9). |

Kun **Fornavn** og **Fødselsdato** skal udfyldes. Tryk **Indsend**. Personen rettes senere med **⚙** ud for navnet (③ på billedet
af PHome Madplans side).

## 6. Den første madplan

Du behøver ikke vente til søndag. **Ti minutter efter**, at den sidste person er tilføjet, laver PHome Madplan selv den første
plan:

- **Midt i ugen** planlægges kun dagene fra **i dag til søndag** – efter kl. 17 fra i morgen (aftensmaden er jo spist).
- Fra næste søndag kl. 7 laves der en hel uge (mandag–søndag) hver uge.

Vil du ikke vente: **Madplan → Ugeplan**, rul ned til **Næste plan**, og tryk **Lav ny plan nu**.

![Lav ny plan nu](billeder/guide/12-lav-ny-plan.png)

Planen tager typisk 20–60 sekunder. Derefter er alle fanerne fyldt ud:

![Ugeplan](billeder/ugeplan.png)

Kommer der en fejl i stedet, så se [Fejlfinding](#14-fejlfinding).

## 7. Telefoner og beskeder

1. Installér **Home Assistant-appen** på telefonen, og log ind. Telefonen dukker op som en enhed, og der kommer en tjeneste som
   `notify.mobile_app_<telefonens_navn>`.
2. Vælg den under personen (**Ret person → Telefon til beskeder**).
3. Slå **Prøvetilstand** fra under **Konfigurér**, når I vil have beskederne.

Beskederne er:

| Besked | Hvornår |
|---|---|
| Ny madplan klar | Når planen er lavet (søndag kl. 7, eller når I laver den). |
| Lørdagsspørgsmålet | Lørdag kl. 19: hvilke retter blev ikke lavet? Tryk *Alt blev lavet* eller *Ingen blev lavet*, vælg retterne i panelet, eller skriv et svar. |
| Spørgsmålet om næste uge | Lørdag kl. 19, når retterne er besvaret: *Hel uge*, *Vælg dage* eller *Ferie*. Svarer I ikke, laves planen søndag kl. 7 til de dage, der ikke er slået fra. |
| Påmindelse om at krydse af | Hver time kl. 8–21, hvis planen venter på svar. |
| Tag kød op | Kl. 19 dagen før (eller 2 dage før), når en ret bruger noget fra fryseren. |
| Påmindelse i butikken | Når man har stået i en dagligvarebutik i 3 minutter (afsnit 8). |
| Vejning | Kun for personer på kur. |

## 8. Påmindelse i butikken

Står en person i **3 minutter** i et supermarked eller hos en købmand fra en dagligvarekæde, inden for den afstand af hjemmet, I har valgt (standard 30 km), får **kun den person**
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
  en dag eller en ret, følger reservationen med. Har I mindst fem pakker kød på lageret (færre i en kort uge), kommer ugens kød
  derfra. Har I færre, bruges de først, og resten af kødet kommer på indkøbslisten. Appen kender pakkerne på navnet, fx *hakket
  oksekød*, *koteletter* eller *kylling*. Fisk tæller ikke med.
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

### Moduler: morgenmad, frokost, madpakker og hvem spiser med

Under **PHome Madplan → ⚙ Konfigurér → Moduler** vælger I, hvad I vil bruge: *Basisvarer*, *Morgenmad og frokost*, *Madpakker* og *Hvem spiser med*.
Slår I et modul fra, forsvinder det fra madplanen og panelet – det, I har skrevet ind, gemmes.

- **Morgenmad og frokost** – fanen af samme navn under Lager. Vælg de varer, I køber fast (brød, pålæg, mejeri, morgenmad, frugt),
  og en rytme pr. vare: hver uge, hver 2.–8. uge eller kun ved *Løbet tør*. Søndag kommer de varer, der efter rytmen slipper op i
  den kommende uge, selv på indkøbslisten. Har I stadig varen, så slet den fra listen – så venter den en rytme mere. Køber I den,
  starter rytmen forfra. Aftensmaden regner aldrig med de faste varer.
- **Madpakker** – sæt *Madpakker om ugen* på personen (afsnit 5). AI'en laver madpakker til hverdagene i planen efter
  madpakkehånden (brød, protein, grønt, frugt, lidt ost eller fedt) og bruger gerne rester fra aftensmaden. Faste varer købes ikke
  igen; resten kommer på indkøbslisten, og samme vare lægges sammen med aftensmadens. Madpakken vises i ugeplanen og som
  *Madpakke i morgen*. Fridage og ferier trækkes ikke fra (et fast antal om ugen).
- **Hvem spiser med** – til familier, hvor ikke alle spiser med hver dag. Slået fra som standard; så laves maden til hele familien
  hver dag. Slået til får personerne (afsnit 5) tre måder at melde fra på:
  - **Fast fravær**: vælg ugedagene under *Spiser ikke med* og evt. *Hver … uge*. Hver anden uge fra fredag til og med tirsdag:
    vælg fredag–tirsdag, *Hver 2. uge* og en fredag, hvor perioden starter, som *Første dag i en periode*.
  - **Kalender**: vælg en kalender til personen. En begivenhed, der dækker kl. 18, betyder *spiser ikke med*. Skriv et *Nøgleord*
    (fx *vagt*), hvis kun nogle begivenheder skal tælle. Kun datoen bruges – titlen sendes aldrig til AI'en.
  - **Afmeld i panelet**: under **Ugeplan** trykker I *Hvem spiser med* ved en ret – eller på en dag under *Næste plan* – og slår
    personerne til og fra. Det går forud for det faste fravær og kalenderen. Automationer kan bruge tjenesten
    `phome_madplan.afmeld` (person, dato og *Spiser med*).

  Planen laver opskriften og indkøbet til dem, der spiser med hver dag, og dage, hvor ingen spiser med, får ingen ret. Melder én
  fra, efter planen er lavet, ændres retten og indkøbet ikke – lav lidt mindre, eller tryk *Byt ret* for en ny ret til dem, der
  spiser med. Gæster regnes ud fra de portioner, retten er lavet til, og *Byt dag* bytter kun dage, hvor lige mange spiser med.
  En dag, hvor ingen spiser med, står i *Ugens retter* med knappen *Hvem spiser med*.

**Feedback på retter:** I opskriften kan I trykke *Lav igen*, *Familiefavorit*, *For kedelig*, *For lang tid* eller *Børnene kunne
lide den*. AI'en bruger det i de næste planer (tryk igen for at fjerne det). En familiefavorit kan komme igen efter to uger.

## 12. Stemme, sensorer og automationer

- **Assist**: "Hvad skal vi have i aften?" og "Hvad skal vi have i morgen?" (dansk). Slået fra i prøvetilstand.
- **Sensorer**: `sensor.phome_i_aften`, `sensor.phome_i_morgen`, `sensor.phome_madplan_status`, `sensor.vaegt_<navn>` (kur)
  og `sensor.phome_opvasketabs` (opvasker).
- **Lister**: de tre `todo.phome_…`-lister kan bruges i dashboards, af andre assistenter og i automationer.
- **Tjenester**: `phome_madplan.lav_plan`, `byt_dage`, `foreslaa_ret`, `en_ret`, `lager_tilfoej`, `tabs_koebt`, `afmeld` m.fl. (se
  **Udviklerværktøjer → Handlinger**).

## 13. Sådan kører ugen

| Hvornår | Hvad sker der |
|---|---|
| **Søndag kl. 7** | Ugens plan (mandag–søndag) og indkøbslisten laves. Er sidste uges retter ikke krydset af, venter den på svar. Var Home Assistant slukket kl. 7, laves planen ved næste hele time (kl. 8–21). |
| **Hver dag kl. 19** | Påmindelse om at tage kød op til i morgen. Pakker til retter, der er lavet, krydses af. |
| **Lørdag kl. 19** | Hvilke retter blev ikke lavet? Svaret tages med i næste uges plan. Bagefter spørges der, om I skal bruge madplan hele næste uge, nogle dage eller slet ikke. |
| **Mandag kl. 0.05** | "Næste søndag" bliver til "Søndag". |
| **Når I handler** | Påmindelse i butikken. |

Venter søndagens plan på svar, laves den, så snart retterne er krydset af som *lavet* i Madplan, eller lørdagsspørgsmålet er
besvaret.

### Styr næste plan

Under **Madplan → Ugeplan → Næste plan**:

- **Dage uden aftensmad** – tryk på en dag og vælg *Ingen aftensmad*, *Spiser ude*, *Finder selv* eller *Rester*. Planen springer
  dagen over.
- **Ferie hele ugen** – der laves ingen madplan den uge, I bliver ikke rykket for svar, og faste varer kommer ikke på
  indkøbslisten. Lørdagen efter spørges der igen. Kommer I hjem før tid, så slå dagene til, og tryk **Lav ny plan nu**.
- **Hvem spiser med** (modulet) – i samme vindue slår I personerne til og fra den dag (afsnit 11).
- **Lås op til 3 varer**, fx *spinat, feta* – de bruges i næste plan.
- **Spar-uge** – de samme friske varer bruges i flere retter, så der købes mindre.

Valgene gælder den næste plan. Lørdag aften kan I vælge dagene på et kort øverst under **I aften**:

<img src="billeder/loerdag.png" alt="Lørdagens spørgsmål om næste uge" width="300">

### Når aftensmaden ikke bliver til noget

Under **I aften** kan retten **flyttes** til en anden dag eller **droppes**. Ved *Drop retten* kan I vælge at spise rester i stedet,
og AI'en foreslår, hvad de købte varer kan bruges til. Det, I ikke har købt endnu, fjernes fra indkøbslisten, og pakker fra
fryseren frigives.

## 14. Fejlfinding

| Problem | Løsning |
|---|---|
| **Madplan vises ikke i sidemenuen** | Genstart Home Assistant efter installationen, og genindlæs browseren (Ctrl+F5). |
| **"AI'en svarede ikke med en hel madplan (…)"** | Årsagen står i parentesen. Den gamle plan er beholdt, og appen prøver selv igen hver hele time kl. 8–21. *Kvoten er brugt op*: vent, den nulstilles i løbet af døgnet. *Nøglen blev afvist*: tjek Gemini-nøglen under **Indstillinger → Enheder & tjenester → Google Gemini**. *Svaret kunne ikke bruges* eller *opskriften til … var ikke hel*: AI'en svarede halvt (beskeden siger, hvad der manglede, fx antal tegn eller FREMGANGSMÅDE) – appen har allerede spurgt én gang til. Tryk **Lav ny plan nu** igen; årsagen står også i loggen (**Indstillinger → System → Logs**). *Tilføj mindst én person*: se afsnit 5. |
| **"Uventet fejl (…) – prøver igen hver time"** | En fejl i PHome Madplan, ikke i din opsætning. Den gamle plan er beholdt. Opret en fejlrapport under [Issues](https://github.com/Vuzeoc/phome-madplan/issues) med teksten i parentesen og linjerne under *"Madplan: planen kunne ikke laves"* i loggen. Fjern nøgler, før du sender. |
| **Hvor skal tilbudsnøglen hen?** | **Indstillinger → Enheder & tjenester → PHome Madplan → ⚙** ud for PHome Madplan → felterne **Nøgle til ShelfAtlas** og **Nøgle til Prej** → **Indsend** (se billederne i afsnit 4). |
| **Ingen tilbudspriser** | Er *Benyt Tjek* slået til, eller er der en nøgle til butikkens kilde (afsnit 4)? Panelet skriver, hvilke butikker der mangler en kilde. Ellers svarer kilden ikke lige nu – så bruges gårsdagens tilbud, og der prøves igen i morgen. |
| **Ingen påmindelse i butikken** | Tjek at *Person* og *Telefon* er valgt, at *Påmindelse i butikken* er krydset af, og at appen må bruge placeringen hele tiden. |
| **Ingen beskeder overhovedet** | Er **Prøvetilstand** stadig slået til? |
| **Gamle udgave af panelet** | Genindlæs siden (Ctrl+F5) efter en opdatering. |

Log: **Indstillinger → System → Logfiler**, og søg på `madplan`. Tryk **Vis alle logfiler** eller **Vis rå logfiler**, hvis der ikke står noget.

## 15. Afinstallation

1. **Indstillinger → Enheder og tjenester → PHome Madplan → ⋮ → Slet**. Lister, sensorer og sidepanel forsvinder, og
   madplanens egne data (madplan, indkøbsliste, lager, vægt og tilbud) slettes fra Home Assistant. Det kan ikke fortrydes. Gamle
   backupper har dem stadig.
2. Fjern den i HACS (eller slet mappen `custom_components/phome_madplan`), og genstart.
