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
