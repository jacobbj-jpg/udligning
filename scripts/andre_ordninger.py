"""Andre ordninger end landsudligningen, kommunens egen skat og udgifter i forhold til behov (2027).

Laver to datafiler:
  data/andre-ordninger-2027.csv   Rå tal fra ministeriets PDF (1.000 kr.), én række pr. kommune.
  data/noegletal-skat-udgift-2027.csv   Afledte nøgletal (regnet her, formler nedenfor).

Kilde: Økonomi- og Indenrigsministeriet, "Tabeller vedr. kommunal udligning og generelle
tilskud 2027" (kopi i kilder/), samletabel 2, 3 og 4.1-4.3. Ordningerne er beskrevet i
"Kommunal udligning og generelle tilskud 2027", kap. 3-5.
Udgifter: Danmarks Statistik, BUDK32, budget 2026 (data/nettodrift-budget-2026.csv).

Afledte nøgletal (forenklet, kun landsudligningen):
  beholder_af_100kr: Hvor mange kr. kommunen selv beholder af den skat, 100 kr. ekstra
    skattegrundlag giver. Kommunen får sin egen skatteprocent (udskrivningsprocent) i skat,
    men udligningen regner med landets gennemsnit T = 389.893.439 / 1.556.591.795 (25,05 %):
      under 90 % af gns. skattegrundlag:  udligning = (75 % + 20 %) × T
      90-125 %:                           udligning = 75 % × T
      over 125 %:                         udligning = 93 % × T, dog højst 93 % × maks(egen pct., 23,25)
                                          (loftet over udligningen, metode afsnit 2.3)
    Effekter via finansiering af tillæg, særlig kompensation og selskabsskat er ikke med.
  udgift_ift_behov_indeks: kommunens andel af landets nettodriftsudgifter (budget 2026) delt
    med kommunens andel af landets udgiftsbehov (2027) × 100. Landet = 100.
    Et højt tal er IKKE det samme som højt serviceniveau: det kan også skyldes struktur,
    effektivitet eller udgifter, modellen ikke måler.

Kontroller (scriptet stopper ved fejl): 98 kommuner i hver tabel; kolonnesummer = HELE LANDET
(afrunding: højst 1 t.kr. pr. kommune); "i alt"-kolonner = summen af deres dele; andre
udligningsordninger summer til 0; samme kommuner som data/udligning-2027.csv.

Brug: python scripts/andre_ordninger.py
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path

import pdfplumber

sys.path.insert(0, str(Path(__file__).resolve().parent))
import udtraek as U  # noqa: E402

ROD = Path(__file__).resolve().parent.parent
PDF = U.STANDARD_PDF
DATA = ROD / "data" / "udligning-2027.csv"
NETTODRIFT = ROD / "data" / "nettodrift-budget-2026.csv"
UD_RAA = ROD / "data" / "andre-ordninger-2027.csv"
UD_NOEGLE = ROD / "data" / "noegletal-skat-udgift-2027.csv"

T = 389893439 / 1556591795 * 100  # landets gennemsnitlige skatteprocent (metode afsnit 8.5)

TABELLER = {
    "st2": ("Samletabel 2. Andre udligningsordninger for 2027", [
        "indvandrere_tilskud", "indvandrere_bidrag", "selskabsskat", "daekningsafgift",
        "andre_udligningsordninger_i_alt"]),
    "st3": ("Samletabel 3. Bloktilskud fordelt efter indbyggertal for 2027", [
        "bloktilskud_ordinaert", "bloktilskud_betinget_service", "bloktilskud_betinget_anlaeg",
        "bloktilskud_i_alt"]),
    "st41": ("Samletabel 4.1. Andre tilskud og reguleringer for 2027 (1)", [
        "finansieringstilskud", "finansieringstilskud_ekstra", "dagtilbud_kvalitet",
        "aeldrepleje_generelt_loeft", "aeldrepleje_styrket_kvalitet", "aeldrepleje_vaerdig",
        "aeldre_ensomhed", "udsatte_oe_og_yderkommuner", "udsatte_hovedstadskommuner_tilskud",
        "udsatte_hovedstadskommuner_bidrag", "graensenaere_kommuner", "hoej_kriminalitet"]),
    "st42": ("Samletabel 4.2. Andre tilskud og reguleringer for 2027 (2)", [
        "furesoe", "vanskeligt_stillede", "vanskelige_oekonomiske_vilkaar", "mindre_oeer",
        "oeer_uden_fast_forbindelse", "faergetakster_gods", "faergetakster_passagerer",
        "momskompensation_gods", "momskompensation_passagerer", "faergedrift",
        "omstillingsstoette_faerger", "kompensation_daekningsafgift", "statsgaranti_2024"]),
    "st43": ("Samletabel 4.3. Andre tilskud og reguleringer for 2027 (3)", [
        "skattenedsaettelser_2024_25_aftale", "skattenedsaettelser_2025_26_aftale",
        "skattenedsaettelser_2022_23_reform", "skattenedsaettelser_2023_24_reform",
        "skattenedsaettelser_2024_25_reform", "skattenedsaettelser_2020_21_permanent",
        "modregning_skattestigninger", "andre_tilskud_i_alt"]),
}


class KontrolFejl(Exception):
    pass


def kontroller(navn, kommuner, land, kol):
    if len(kommuner) != 98:
        raise KontrolFejl(f"{navn}: {len(kommuner)} kommuner, ventede 98")
    for k in kol:
        s = sum(v[k] for v in kommuner.values())
        if abs(s - land[k]) > 98:
            raise KontrolFejl(f"{navn} {k}: sum {s} ≠ HELE LANDET {land[k]}")


def main():
    with pdfplumber.open(PDF) as pdf:
        t = {n: U.laes_tabel(pdf, titel, kol) for n, (titel, kol) in TABELLER.items()}
    for n, (kommuner, land) in t.items():
        kontroller(n, kommuner, land, TABELLER[n][1])

    with open(DATA, encoding="utf-8") as f:
        base = {r["kommunekode"]: r for r in csv.DictReader(f)}
    with open(NETTODRIFT, encoding="utf-8") as f:
        drift = {r["kommune"]: int(r["nettodriftsudgifter_budget2026_1000kr"]) for r in csv.DictReader(f)}
    for n, (kommuner, _) in t.items():
        if set(kommuner) != set(base):
            raise KontrolFejl(f"{n}: andre kommuner end i datafilen")
    if set(drift) != {r["kommune"] for r in base.values()}:
        raise KontrolFejl("nettodrift: kommunenavne passer ikke med datafilen")

    raa, noegle = [], []
    for kode, b in base.items():
        r = {"kommunekode": kode, "kommune": b["kommune"]}
        for n in t:
            r.update({k: int(t[n][0][kode][k]) for k in TABELLER[n][1]})
        if r["andre_udligningsordninger_i_alt"] != sum(r[k] for k in TABELLER["st2"][1][:4]):
            raise KontrolFejl(f"{b['kommune']}: samletabel 2 kol. 5 ≠ kol. 1-4")
        if r["bloktilskud_i_alt"] != sum(r[k] for k in TABELLER["st3"][1][:3]):
            raise KontrolFejl(f"{b['kommune']}: samletabel 3 kol. 4 ≠ kol. 1-3")
        dele = TABELLER["st41"][1] + TABELLER["st42"][1] + TABELLER["st43"][1][:7]
        if abs(r["andre_tilskud_i_alt"] - sum(r[k] for k in dele)) > 12:
            raise KontrolFejl(f"{b['kommune']}: samletabel 4.3 kol. 8 ≠ summen af 4.1-4.3")
        r["samlet_udligning_1000kr"] = int(b["samlet_udligning_1000kr"])
        r["samlet_udligning_inkl_andre_udligningsordninger_1000kr"] = (
            r["samlet_udligning_1000kr"] + r["andre_udligningsordninger_i_alt"])
        raa.append(r)

    if sum(r["andre_udligningsordninger_i_alt"] for r in raa) != 0:
        raise KontrolFejl("andre udligningsordninger summer ikke til 0")

    N = sum(int(b["indbyggere"]) for b in base.values())
    BG = sum(int(b["beskatningsgrundlag_1000kr"]) for b in base.values())
    UB = sum(int(b["udgiftsbehov_i_alt_1000kr"]) for b in base.values())
    D = sum(drift.values())
    for b in base.values():
        egen = float(b["udskrivningsprocent"])
        indeks = int(b["beskatningsgrundlag_1000kr"]) / int(b["indbyggere"]) / (BG / N) * 100
        if indeks < 90:
            udl = 0.95 * T
        elif indeks <= 125:
            udl = 0.75 * T
        else:
            udl = min(0.93 * T, 0.93 * max(egen, 23.25))
        ud = (drift[b["kommune"]] / D) / (int(b["udgiftsbehov_i_alt_1000kr"]) / UB) * 100
        noegle.append({
            "kommunekode": b["kommunekode"], "kommune": b["kommune"],
            "egen_skatteprocent": egen, "landets_skatteprocent": round(T, 2),
            "skattegrundlag_indeks": round(indeks, 1),
            "skat_af_100kr": round(egen, 2), "udligning_af_100kr": round(udl, 2),
            "beholder_af_100kr": round(egen - udl, 2),
            "nettodrift_budget2026_1000kr": drift[b["kommune"]],
            "udgift_ift_behov_indeks": round(ud, 1),
        })

    for sti, rows in ((UD_RAA, raa), (UD_NOEGLE, noegle)):
        with open(sti, "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
        print(f"Skrev {sti.relative_to(ROD)} ({len(rows)} kommuner)")


if __name__ == "__main__":
    main()
