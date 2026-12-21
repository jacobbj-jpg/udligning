"""Samlet landsudligning pr. kommune 2021-2027 (1.000 kr., løbende priser) til data/udligning-historik-2021-2027.csv.

Kilder (Økonomi- og Indenrigsministeriet, kopier i kilder/historik/):
  - 2021-2023: "Regneark til brug for selvbudgettering", ark "Bilag 1" (bilagstabel 1).
    Kolonne 3-12 i arket er samletabel 1's kolonne 1-10. Samlet udligning = summen af dem.
    Ministeriet udgiver ikke samletabellen som selvstændig PDF for de år på oim.dk.
  - 2024-2026: "Tabeller vedr. kommunal udligning og generelle tilskud", samletabel 1, kolonne 11.
  - 2027: data/udligning-2027.csv (samme kilde, lavet af scripts/udtraek.py).
  Årssider: https://www.oim.dk/arbejdsomraader/kommunal-og-regionaloekonomi/tilskud-og-udligning/tilskud-og-udligning-for-kommunerne/

Kontroller (scriptet stopper ved fejl):
  1. Hvert år har præcis de samme 98 kommuner som 2027.
  2. Hvert år summer til 0 (udligningen flytter penge mellem kommuner).
  3. For 2024 giver regnearket og PDF'en samme tal for alle 98 kommuner.

Brug: python scripts/historik.py
Kræver: pdfplumber, xlrd.
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path

import pdfplumber
import xlrd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import udtraek as U  # noqa: E402

ROD = Path(__file__).resolve().parent.parent
KILDER = ROD / "kilder" / "historik"
UD = ROD / "data" / "udligning-historik-2021-2027.csv"
AAR = range(2021, 2028)
# Navne, der staves anderledes i ældre regneark og tabeller end i 2027-datafilen
ALIAS = {"Århus": "Aarhus", "Bornholm": "Bornholms kommune"}


class KontrolFejl(Exception):
    pass


def fra_regneark(sti: Path) -> dict[str, float]:
    ark = xlrd.open_workbook(sti).sheet_by_name("Bilag 1 ")
    ud = {}
    for r in range(ark.nrows):
        kode = ark.cell_value(r, 0)
        if isinstance(kode, float) and kode > 100:
            navn = str(ark.cell_value(r, 1)).strip()
            ud[ALIAS.get(navn, navn)] = sum(float(ark.cell_value(r, c) or 0) for c in range(2, 12))
    return ud


def fra_pdf(aar: int, sti: Path) -> dict[str, float]:
    kol = U.TABELLER["samletabel1"]["kolonner"]
    with pdfplumber.open(sti) as pdf:
        kommuner, _ = U.laes_tabel(pdf, f"Samletabel 1. Det generelle kommunale udligningssystem for {aar}", kol)
    return {ALIAS.get(v["navn"], v["navn"]): float(v["samlet_udligning_1000kr"]) for v in kommuner.values()}


def main() -> dict[int, dict[str, float]]:
    res = {a: fra_regneark(KILDER / f"selvbudgettering-{a}.xls") for a in (2021, 2022, 2023)}
    for a in (2024, 2025, 2026):
        res[a] = fra_pdf(a, KILDER / f"tabeller-{a}.pdf")
    with open(ROD / "data" / "udligning-2027.csv", encoding="utf-8") as f:
        res[2027] = {r["kommune"]: float(r["samlet_udligning_1000kr"]) for r in csv.DictReader(f)}
    navne = sorted(res[2027])
    for a in AAR:
        if sorted(res[a]) != navne:
            raise KontrolFejl(f"{a}: kommunerne afviger fra 2027: {set(res[a]) ^ set(navne)}")
        if abs(sum(res[a].values())) > 0.5:
            raise KontrolFejl(f"{a}: summerer til {sum(res[a].values())}, ikke 0")
    r24 = fra_regneark(KILDER / "selvbudgettering-2024.xls")
    if any(abs(r24[n] - res[2024][n]) > 0.5 for n in navne):
        raise KontrolFejl("2024: regneark og PDF giver forskellige tal")
    with open(UD, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["kommune"] + [f"samlet_{a}_1000kr" for a in AAR])
        for n in navne:
            w.writerow([n] + [int(round(res[a][n])) for a in AAR])
    print(f"Skrev {UD.relative_to(ROD)}: 98 kommuner, {len(AAR)} år, alle kontroller bestået.")
    return res


if __name__ == "__main__":
    main()
