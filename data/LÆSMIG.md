# Datafil: udligning-2027.csv

Én række pr. kommune (98). Lavet af `scripts/udtraek.py` fra ministeriets PDF
(kopi i `kilder/`, kildeoplysninger og kontrolsum i `udligning-2027.kilde.json`).

**Kilde:** Økonomi- og Indenrigsministeriet, "Tabeller vedr. kommunal udligning og
generelle tilskud 2027" (juli 2026), samletabel 1, tabel 1.2, 1.3, 2 og 3.1-3.3.
https://www.oim.dk/publikationer/oekonomiske-publikationer/2026/jul/tilskud-og-udligning-for-kommuner-i-2027

**Fortegn:** Plus betyder, at kommunen *modtager* penge. Minus betyder, at kommunen *betaler*.

**Enheder:** Kolonner, der ender på `_1000kr`, er i 1.000 kr. (som i PDF'en). `_kr` er hele kroner.

| Kolonner | Fra |
|---|---|
| `udligning_beskatningsgrundlag_1000kr` … `samlet_udligning_1000kr` | Samletabel 1, kolonne 1-11 |
| `udskrivningsprocent` … `beskatningsgrundlag_pr_indbygger_1000kr` | Tabel 2, kolonne 1-8 og 10 |
| `udgiftsbehov_socialt_1000kr`, `udgiftsbehov_alder_1000kr`, `udgiftsbehov_i_alt_1000kr`, `indbyggere`, `udgiftsbehov_pr_indbygger_kr` | Tabel 3.1, kolonne 1-5 |
| `krit_uden_beskaeftigelse` … `krit_lav_middellevetid`, `socialt_indeks` | Tabel 3.2, kolonne 1-19 (de 18 sociale kriterier og indekset, hele landet = 100) |
| `alder_00_05` … `alder_85_`, `nedgang_befolkning` | Tabel 3.3, kolonne 1-16 (antal borgere i hver aldersgruppe; nedgang er et 3-års gennemsnit) |
| `region` | Afledt: REGION-rækkerne i samletabel 1 |
| `samlet_udligning_pr_indbygger_kr` | Afledt: samlet udligning × 1000 / indbyggere, afrundet |

**Vægte:** `data/sociale-vaegte-2027.csv` har de 18 vægte fra tabel 1.3 (pkt. 02-19), koblet til kolonnerne fra tabel 3.2. En test genskaber ministeriets sociale udgiftsbehov ud fra vægtene (afvigelse højst 1.000 kr.).

**Aldersbeløb:** `data/alders-beloeb-2027.csv` har de 16 aldersvægte og enhedsbeløb (kr. pr. borger) fra tabel 1.2 (pkt. 06-21), koblet til kolonnerne fra tabel 3.3. En test genskaber ministeriets aldersbestemte udgiftsbehov ud fra dem (afvigelse højst 1.000 kr.). Scriptet tjekker også, at tabel 3.3 kolonne 17 passer med tabel 3.1.

**Kontroller** (scriptet stopper, hvis én fejler): 98 kommuner i hver tabel; kolonnesummer =
ministeriets "HELE LANDET" (præcist for samletabel 1, afrunding tilladt i tabel 2 og 3.1);
samlet udligning summer til 0; kolonne 11 = kolonne 1-10; udgiftsbehov i alt = socialt + alder;
samme indbyggertal i tabel 2 og 3.1. Facitliste for 5 kommuner: `tests/facitliste-2027.csv`.

**Opdatering:** `pip install -r requirements.txt` og `python scripts/udtraek.py ny.pdf`.

# Andre ordninger og nøgletal (2027)

`scripts/andre_ordninger.py` laver to filer fra samme PDF:

- `andre-ordninger-2027.csv` (1.000 kr.): samletabel 2 (indvandrere, selskabsskat, dækningsafgift),
  samletabel 3 (bloktilskud efter indbyggertal) og samletabel 4.1-4.3 (33 andre tilskud og reguleringer),
  plus samlet udligning inkl. andre udligningsordninger (samletabel 1 kol. 11 + samletabel 2 kol. 5).
- `noegletal-skat-udgift-2027.csv` (afledt, formler øverst i scriptet): hvad kommunen beholder af
  skatten af 100 kr. ekstra skattegrundlag (forenklet, kun landsudligningen) og udgifter (DST BUDK32,
  budget 2026) i forhold til beregnet udgiftsbehov, landet = 100. Indekset måler ikke serviceniveau.

Kontroller: 98 kommuner, kolonnesummer = HELE LANDET, i alt-kolonner = deres dele, andre
udligningsordninger summer til 0. Test: `tests/test_andre_ordninger.py`.

# Statistisk model (målepunkt, ikke forslag)

`scripts/statistisk_model.py` beregner, hvordan udligningen af udgiftsbehov ville se ud,
hvis vægtene blev sat ud fra kommunernes faktiske udgifter i stedet for politiske aftaler.
Samme kriterier som loven; data afgør kun vægtene. Metoden står øverst i scriptet.

| Fil | Indhold |
|---|---|
| `nettodrift-budget-2026.csv` | Nettodriftsudgifter pr. kommune, budget 2026, 1.000 kr. Danmarks Statistik, BUDK32, hovedkonto 0-6, dranst 1+2, art i alt (landet 469,7 mia. kr.). |
| `statistisk-model-2027.csv` | Pr. kommune: lovens udligning af udgiftsbehov (samletabel 1 kol. 7, genberegnet) og forskellen i model A og B, med 5-95 %-spænd fra bootstrap. Plus = kommunen ville modtage mere. |
| `statistisk-model-vaegte-2027.csv` | Model B: de 18 sociale vægte fra data mod lovens. |
| `statistisk-model-varianter-2027.csv` | Følsomhed: begge modeller med tre forskellige måder at tage højde for kommunens rigdom. |
| `statistisk-model-2027.noegletal.json` | Forklaringsgrad (R²), socialandel, flyttet beløb. |

**Model A:** lovens aldersbeløb og sociale vægte beholdes; data afgør kun fordelingen alder/socialt.
**Model B:** alle 18 sociale vægte afgøres af data.
**Forbehold:** budget er plan, ikke regnskab; en høj udgift kan være kommunens eget valg;
kommunernes udgifter er delvis betalt af den nuværende udligning; 98 kommuner er få
observationer til 19 vægte, så model B's enkelte vægte er usikre.
