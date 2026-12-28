<p align="center"><img src="docs/billeder/logo.png" alt="PHome Madplan" width="420"></p>

<p align="center"><b>Familiens madplan i Home Assistant – lavet af AI ud fra ugens tilbud, jeres lager og jeres familie.</b><br>
<i>A family meal planner for Home Assistant (Danish). English summary at the bottom.</i></p>

---

PHome Madplan laver hver søndag en madplan for hele ugen ud fra tilbudsaviserne i de butikker, I vælger, det I har i
fryseren, og hvad familien spiser. Planen har aftensmad hver dag og, hvis I vil, madpakker og faste varer til morgenmad og frokost. Den skriver indkøbslisten sorteret efter butikkens afdelinger, minder jer om at tage kød op af
fryseren, og giver en besked, når I står i en dagligvarebutik og stadig mangler noget.

![I aften](docs/billeder/i-aften.png)

## Det kan den

- **Ugeplan fra tilbud** – søndag kl. 7 laves ugens 7 aftensmåltider ud fra ugens tilbud (REMA 1000, Lidl, Netto, Bilka, føtex,
  Kvickly, SuperBrugsen, 365discount, MENY, SPAR m.fl.), jeres lager og rester. Starter I midt i ugen, laves den første plan fra
  i dag til søndag. Ugeplanen viser øverst, hvad der er på tilbud, og hvilke varer der går igen i flere retter.
- **Tilbud uden nøgle** – tilbuddene kommer fra eTilbudsavis (Tjek) og kræver ingen nøgle. Gratis nøgler fra ShelfAtlas og Prej er
  valgfri og bruges som reserve: svarer én kilde ikke, prøves den næste.
- **Ét sted eller flere steder** – vælg, om I handler i én butik om ugen (den, hvis tilbud passer bedst), eller om hver tilbudsvare
  skal købes, hvor den er billigst. En butik mere kommer kun med, når den sparer mindst det beløb, I vælger.
- **Styr næste plan** – markér dage uden aftensmad (ingen, spiser ude, finder selv, rester), lås op til 3 varer, der skal bruges,
  eller vælg en spar-uge, hvor de samme friske varer går igen. Sæt maks tid for en ret på hverdage og i weekenden.
- **Opskrifter med smag** – AI'en bygger retterne med en aromatisk base, flere smagsgivere og balance mellem salt, syre, fedt og
  sødme. Mangler en ret i ugeplanen krydderi, sovs eller forklaring, bliver AI'en bedt om at skrive den om, før planen gemmes.
  Skærmen holdes tændt, mens opskriften er åben.
- **Ikke samme ret ugen efter** – samme slags kød med samme tilbehør tæller som samme ret, også under et nyt navn. Ligner en ret
  en fra ugen før, bliver AI'en bedt om at finde på noget andet, og lykkes det ikke, får I besked.
- **Feedback på retter** – "Lav igen", "Familiefavorit", "For kedelig", "For lang tid", "Børnene kunne lide den". AI'en bruger
  det i de næste planer.
- **Det spiser vi ikke og allergier** – to felter i indstillingerne. AI'en bruger dem aldrig, og står et allergi-ord alligevel i en ny
  plan, kommer der en besked. Læs altid selv varedeklarationen.
- **Portioner efter alder** – børnenes portioner følger med, når de bliver ældre (NNR 2023). Familien deler retten, og kun den, der
  er på kur, får en afvejet portion.
- **Indkøbsliste i afdelinger** med tilbudspriser, "bruges på"-dage, faste varer hver uge og en kurv til det, der er købt.
- **Lager** – fryser, køleskab og skab med søgning og faner; ens pakker vises samlet, men gemmes hver for sig. Påmindelse kl. 19 om at
  tage kød op (følger med, når dage eller retter byttes), og varer med udløbsdato planlægges først.
- **Basisvarer – jeres køkken** – vælg fra et katalog med saucer, krydderier, olie, bouillon, tørvarer, dåser m.m. AI'en bruger dem
  aktivt i opskrifterne (med mængde), men de kommer kun på indkøbslisten, når I trykker "Løbet tør".
- **Morgenmad og frokost (valgfri)** – faste varer som rugbrød, pålæg, mælk og havregryn med en rytme ("hver uge", "hver 3. uge").
  De kommer selv på indkøbslisten søndag, når de slipper op – har I dem stadig, så slet dem bare fra listen.
- **Madpakker (valgfri)** – vælg antal madpakker om ugen pr. person. AI'en planlægger dem efter madpakkehånden, gerne med rester fra
  aftensmaden, og køber kun det ekstra.
- **Hvem spiser med (valgfri)** – fast fravær pr. person (fx hver anden uge fredag–tirsdag), en kalender pr. person eller afmelding
  i panelet. Opskrifter og indkøb laves til dem, der spiser med den dag.
- **Lørdagsspørgsmålet** – lørdag kl. 19 spørger den, hvilke retter der ikke blev lavet, så resterne kommer med i næste uge. Ét tryk
  på "Alt blev lavet" eller "Ingen blev lavet" er nok, eller vælg det, I sprang over.
- **Hel uge, nogle dage eller ferie** – bagefter spørger den om næste uge. Vælg hele ugen, kun de dage I har brug for, eller ferie.
  På en ferieuge laves der ingen madplan, og der kommer ingen faste varer på indkøbslisten. Svarer I ikke, laves planen som ellers.
- **Byt dag, byt ret, ret retten, gæster og "én ret af det, vi har"** – AI'en foreslår, I bestemmer. *Ret retten* beholder
  dagens ret og ændrer kun det, I skriver, fx "uden rødkål".
- **Flyt eller drop dagens ret** – bliver det ikke til noget i aften, kan retten flyttes eller droppes. Ved drop foreslår AI'en,
  hvad de købte varer kan bruges til, og det, I ikke har købt endnu, fjernes fra indkøbslisten.
- **Hele ugen på I aften** – aftenens ret står øverst, og ugens andre retter står småt under, så alle opskrifter kan åbnes
  derfra – også på telefonen.
- **Påmindelse i butikken** – står man i et supermarked eller hos en købmand fra en dagligvarekæde (fra OpenStreetMap, inden for en afstand af hjemmet, I selv vælger – standard 30 km)
  i 3 minutter, får kun den, der er der, en besked med det, der mangler.
- **Kur (valgfri)** – vægt, mål, dagsbudget, hyggeberegner og et vejledende kalorietal pr. person.
- **Opvasketabs (valgfri)** – vælger I jeres opvasker, tælles tabs ned ved hver vask og kommer på listen, når de er ved at slippe op.
- **Assist og stemme** – "Hvad skal vi have i aften?" og sensorer til jeres egne automationer og dashboards.

| Ugeplan | Indkøb |
|---|---|
| ![Ugeplan](docs/billeder/ugeplan.png) | ![Indkøb](docs/billeder/indkob.png) |
| **Lager** | **Basisvarer** |
| ![Lager](docs/billeder/lager.png) | ![Basisvarer](docs/billeder/basisvarer.png) |
| **Vægt og kost** | |
| ![Vægt og kost](docs/billeder/vaegt.png) | |

<p align="center"><img src="docs/billeder/mobil-i-aften.png" alt="På mobilen" width="270">&nbsp;&nbsp;<img src="docs/billeder/mobil-indkob.png" alt="Indkøb på mobilen" width="270">&nbsp;&nbsp;<img src="docs/billeder/loerdag.png" alt="Lørdagens spørgsmål om næste uge" width="270"></p>

## Installation

Kort fortalt:

1. Søg efter **PHome Madplan** i HACS (Marketplace), og tryk **Download**. Kan du ikke finde den, så tilføj
   `https://github.com/Vuzeoc/phome-madplan` som *custom repository* (type *Integration*). Du kan også kopiere
   `custom_components/phome_madplan` til `/config/custom_components/`.
2. Genstart Home Assistant.
3. Sæt en AI op, der kan lave opgaver (fx **Google Gemini** med en gratis API-nøgle).
4. **Indstillinger → Enheder og tjenester → Tilføj integration → PHome Madplan**, og tilføj familien med **Tilføj person**.

👉 **[Den grundige installationsguide](docs/INSTALLATION.md)** gennemgår hvert trin, også telefoner, påmindelse i butikken, kur,
opvasker og fejlfinding.

## Krav

- Home Assistant 2026.11 eller nyere.
- En AI-integration med *AI Task* (fx Google Gemini – gratis nøgle fra Google AI Studio er nok).

**Valgfrit:**

- Gratis nøgler fra ShelfAtlas og Prej som reserve til tilbuddene.
- Home Assistant-appen på telefonerne (beskeder og påmindelse i butikken).

## Data og privatliv

- **Tilbud** hentes højst én gang om dagen pr. butik fra [eTilbudsavis](https://etilbudsavis.dk/agenter) (Tjeks åbne adgang for
  AI-assistenter). Tilbuddene er lokale, så butikken og hjemmets placering, afrundet til ca. 10 km, sendes med. Tjek gemmer
  søgningerne, men uden login er de ikke knyttet til jer. Det kan slås fra under ⚙ *Konfigurér* → *Benyt Tjek*.
- **Reserve til tilbud**: [ShelfAtlas](https://shelfatlas.com) (REMA 1000, Lidl, Netto, Bilka, føtex, MENY, SPAR m.fl.) og
  [Prej](https://prej.dk) (Coop-butikkerne og nemlig) med jeres egne nøgler. For REMA 1000 bruges REMA's egen app som sidste
  reserve – en uofficiel adgang, som kan ændre sig uden varsel. Her sendes kun butikkens navn, aldrig noget om jer.
- **Butikker** til påmindelsen hentes fra OpenStreetMap (Overpass) – kun områdets hjørner sendes, aldrig jeres position. Hvert
  område hentes én gang og huskes en måned.
- **AI'en** får familiens fornavne og alder, for personer på kur også køn og dagligt kaloriemål, samt jeres lager, basisvarer og
  indkøbsliste. Den får også det, I selv skriver ind: allergier og det, I ikke kan lide, favoritter, feedback på retter, hvem der
  spiser med hvilke dage, og jeres svar om ugens retter. Den får aldrig fødselsdato, vægt eller højde fra appens felter.
- Alt andet bliver i jeres Home Assistant.

Kalorietallet er et vejledende estimat og ikke rådgivning. Det gælder ikke ved graviditet eller amning. Ved sygdom eller medicin:
tal med jeres læge.

---

## English summary

PHome Madplan is a Home Assistant custom integration that plans the family's meals for the week – dinners and, if you want, packed lunches and breakfast/lunch staples – with an AI (any AI Task
entity, e.g. Google Gemini on the free tier), based on this week's offers in Danish supermarkets (from eTilbudsavis, no key
needed; optional free keys from ShelfAtlas and Prej as backup), your freezer stock and your
family's ages – and the staples you pick from a catalogue (sauces, spices, oils, dry goods), which it uses actively without putting
them on the list. It writes the shopping list by store section, reminds you to thaw meat, asks on Saturday which dishes were not
made and whether you need a plan for the whole next week, some days or none (holiday), and pings only the person standing in a grocery store. Optional: diet tracking per person, dishwasher-tab counting and who eats with you each day (fixed absence, calendar or opt-out).
Everything is set up in the UI (config flow, one subentry per family member). The app and the AI prompts are in Danish; the
setup screens are translated to English. See the [installation guide](docs/INSTALLATION.md) (Danish).

License: MIT.
