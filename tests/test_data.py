"""Test af datafilen: 98 kommuner, kontrolsum og facitliste.

Kør: python -m unittest discover tests
Facitlisten (tests/facitliste-2027.csv) er tastet ind fra ministeriets PDF
med et andet værktøj (pdftotext) end scriptet bruger (pdfplumber), så en
fejl i scriptets aflæsning ikke kan gå igen i facit.
"""

import csv
import unittest
from pathlib import Path

ROD = Path(__file__).resolve().parent.parent
DATA = ROD / "data" / "udligning-2027.csv"
FACIT = ROD / "tests" / "facitliste-2027.csv"


def laes(sti):
    with open(sti, encoding="utf-8") as f:
        return list(csv.DictReader(f))


class TestDatafil(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raekker = laes(DATA)
        cls.efter_kode = {r["kommunekode"]: r for r in cls.raekker}

    def test_98_kommuner(self):
        self.assertEqual(len(self.raekker), 98)
        self.assertEqual(len(self.efter_kode), 98)

    def test_udligningen_summer_til_nul(self):
        total = sum(int(r["samlet_udligning_1000kr"]) for r in self.raekker)
        self.assertEqual(total, 0)

    def test_facitliste(self):
        for facit in laes(FACIT):
            raekke = self.efter_kode[facit["kommunekode"]]
            self.assertEqual(raekke["kommune"], facit["kommune"])
            for kol, vaerdi in facit.items():
                if kol in ("kommunekode", "kommune", "kilde"):
                    continue
                with self.subTest(kommune=facit["kommune"], kolonne=kol):
                    self.assertEqual(int(raekke[kol]), int(vaerdi))

    def test_sociale_vaegte_genskaber_ministeriets_udgiftsbehov(self):
        """Socialt udgiftsbehov = puljen (tabel 1.2 pkt. 02) x sum(vægt x kommunens andel af kriteriet).
        Tjekker, at vores forståelse af motoren og aflæsningen af tabel 3.2 passer."""
        vaegte = laes(ROD / "data" / "sociale-vaegte-2027.csv")
        self.assertEqual(len(vaegte), 18)
        self.assertAlmostEqual(sum(float(v["vaegt_pct"]) for v in vaegte), 100)
        pulje = 157_176_525
        total = {v["kolonne"]: sum(float(r[v["kolonne"]]) for r in self.raekker) for v in vaegte}
        for r in self.raekker:
            andel = sum(float(v["vaegt_pct"]) / 100 * float(r[v["kolonne"]]) / total[v["kolonne"]]
                        for v in vaegte)
            with self.subTest(kommune=r["kommune"]):
                self.assertLessEqual(abs(pulje * andel - int(r["udgiftsbehov_socialt_1000kr"])), 1)

    def test_aldersbeloeb_genskaber_ministeriets_udgiftsbehov(self):
        """Aldersbestemt udgiftsbehov = sum(antal i aldersgruppen x enhedsbeløb), tabel 1.2 og 3.3."""
        beloeb = laes(ROD / "data" / "alders-beloeb-2027.csv")
        self.assertEqual(len(beloeb), 16)
        for r in self.raekker:
            behov = sum(float(r[b["kolonne"]]) * float(b["enhedsbeloeb_kr"]) for b in beloeb) / 1000
            with self.subTest(kommune=r["kommune"]):
                self.assertLessEqual(abs(behov - int(r["udgiftsbehov_alder_1000kr"])), 1)


if __name__ == "__main__":
    unittest.main()
