<p align="center"><img src="docs/billeder/logo.png" alt="PHome Madplan" width="420"></p>

<p align="center"><b>Familiens madplan i Home Assistant – lavet af AI ud fra ugens tilbud, jeres lager og jeres familie.</b><br>
<i>A family meal planner for Home Assistant (Danish). English summary at the bottom.</i></p>

---

PHome Madplan laver hver søndag en aftensmadplan for hele ugen ud fra tilbudsaviserne i de butikker, I vælger, det I har i
fryseren, og hvad familien spiser. Den skriver indkøbslisten sorteret efter butikkens afdelinger, minder jer om at tage kød op af
fryseren, og giver en besked, når I står i en dagligvarebutik og stadig mangler noget.

Alt sættes op i Home Assistants brugerflade. Der skal ikke skrives YAML.

![I aften](docs/billeder/i-aften.png)

## Det kan den

- **Ugeplan fra tilbud** – søndag kl. 7 laves ugens 7 aftensmåltider ud fra ugens tilbud (REMA 1000, Lidl, Netto, Bilka, føtex,
  Kvickly, SuperBrugsen, 365discount, MENY, SPAR m.fl.), jeres lager og rester. Starter I midt i ugen, laves den første plan fra
  i dag til søndag.
- **Opskrifter i køkkenet** – ingredienser, trin og portioner. Skærmen holdes tændt, mens opskriften er åben.
- **Portioner efter alder** – børnenes portioner følger med, når de bliver ældre (NNR 2023). Familien deler retten, og kun den, der
  er på kur, får en afvejet portion.
- **Indkøbsliste i afdelinger** med tilbudspriser, "bruges på"-dage, faste varer hver uge og en kurv til det, der er købt.
- **Lager** – fryser, køleskab, skab og krydderier. Påmindelse kl. 19 om at tage kød op, og varer med udløbsdato planlægges først.
- **Lørdagsspørgsmålet** – lørdag kl. 19 spørger den, hvilke retter der ikke blev lavet, så resterne kommer med i næste uge.
- **Byt dag, byt ret, gæster og "én ret af det, vi har"** – AI'en foreslår, I bestemmer.
- **Påmindelse i butikken** – står man i en dagligvarebutik (supermarked, købmand eller kiosk – hele Danmark, fra OpenStreetMap)
  i 3 minutter, får kun den, der er der, en besked med det, der mangler.
- **Kur (valgfri)** – vægt, mål, dagsbudget, hyggeberegner og et vejledende kalorietal pr. person.
- **Opvasketabs (valgfri)** – vælger I jeres opvasker, tælles tabs ned ved hver vask og kommer på listen, når de er ved at slippe op.
- **Assist og stemme** – "Hvad skal vi have i aften?" og sensorer til jeres egne automationer og dashboards.

| Ugeplan | Indkøb |
|---|---|
| ![Ugeplan](docs/billeder/ugeplan.png) | ![Indkøb](docs/billeder/indkob.png) |
| **Lager** | **Vægt og kost** |
| ![Lager](docs/billeder/lager.png) | ![Vægt og kost](docs/billeder/vaegt.png) |

<p align="center"><img src="docs/billeder/mobil-i-aften.png" alt="På mobilen" width="300">&nbsp;&nbsp;<img src="docs/billeder/mobil-indkob.png" alt="Indkøb på mobilen" width="300"></p>

## Installation

Kort fortalt:

1. Installér via HACS som *custom repository* (`https://github.com/Vuzeoc/phome-madplan`, type *Integration*) – eller kopiér
   `custom_components/phome_madplan` til `/config/custom_components/`.
2. Genstart Home Assistant.
3. Sæt en AI op, der kan lave opgaver (fx **Google Gemini** med en gratis API-nøgle).
4. **Indstillinger → Enheder og tjenester → Tilføj integration → PHome Madplan**, og tilføj familien med **Tilføj person**.

👉 **[Den grundige installationsguide](docs/INSTALLATION.md)** gennemgår hvert trin, også telefoner, påmindelse i butikken, kur,
opvasker og fejlfinding.

## Krav

- Home Assistant 2026.11 eller nyere.
- En AI-integration med *AI Task* (fx Google Gemini – gratis nøgle fra Google AI Studio er nok).
- Valgfrit: Home Assistant-appen på telefonerne (beskeder og påmindelse i butikken).

## Data og privatliv

- **Tilbud** hentes fra eTilbudsavis (Tjek) uden konto. Det er en uofficiel adgang, som kan ændre sig uden varsel.
- **Butikker** til påmindelsen hentes fra OpenStreetMap (Overpass) – kun områdets hjørner sendes, aldrig jeres position. Hvert
  område hentes én gang og huskes en måned.
- **AI'en** får familiens fornavne og alder, men aldrig fødselsdato, vægt eller højde.
- Alt andet bliver i jeres Home Assistant.

Kalorietallet er et vejledende estimat og ikke rådgivning. Det gælder ikke ved graviditet eller amning. Ved sygdom eller medicin:
tal med jeres læge.

## Tak

Idéer fra [Clahen86/ha-madplan](https://github.com/Clahen86/ha-madplan) (MIT). Koden er skrevet fra bunden.

---

## English summary

PHome Madplan is a Home Assistant custom integration that plans the family's dinners for the week with an AI (any AI Task
entity, e.g. Google Gemini on the free tier), based on this week's offers in Danish supermarkets, your freezer stock and your
family's ages. It writes the shopping list by store section, reminds you to thaw meat, asks on Saturday which dishes were not
made, and pings only the person standing in a grocery store. Optional: diet tracking per person and dishwasher-tab counting.
Everything is set up in the UI (config flow, one subentry per family member). The app and the AI prompts are in Danish; the
setup screens are translated to English. See the [installation guide](docs/INSTALLATION.md) (Danish).

License: MIT.
