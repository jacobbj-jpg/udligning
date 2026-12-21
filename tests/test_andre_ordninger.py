"""Test af andre ordninger og nøgletal for skat og udgifter (scripts/andre_ordninger.py).

Facit er skrevet af fra ministeriets PDF (tabeller 2027, samletabel 2, 3 og 4.3; tabel 7).
Kør: python -m unittest discover tests
"""

import csv
import unittest
from pathlib import Path

ROD = Path(__file__).resolve().parent.parent

FACIT = {  # kommune: (selskabsskat, andre udligningsordninger i alt, bloktilskud i alt, andre tilskud i alt)
    "København": (-545616, -441192, 5194596, 703824),
    "Gentofte": (-99288, -97968, 574668, -13800),
    "Lolland": (34164, 30816, 292860, 250188),
    "Billund": (-269016, -263076, None, None),
}


def laes(navn):
    with open(ROD / "data" / navn, encoding="utf-8") as f:
        return {r["kommune"]: r for r in csv.DictReader(f)}


class TestAndreOrdninger(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.a = laes("andre-ordninger-2027.csv")
        cls.n = laes("noegletal-skat-udgift-2027.csv")

    def test_98_kommuner(self):
        self.assertEqual(len(self.a), 98)
        self.assertEqual(len(self.n), 98)

    def test_facit(self):
        kol = ("selskabsskat", "andre_udligningsordninger_i_alt", "bloktilskud_i_alt", "andre_tilskud_i_alt")
        for kommune, tal in FACIT.items():
            for k, v in zip(kol, tal):
                if v is not None:
                    self.assertEqual(int(self.a[kommune][k]), v, (kommune, k))

    def test_andre_udligningsordninger_summer_til_0(self):
        self.assertEqual(sum(int(r["andre_udligningsordninger_i_alt"]) for r in self.a.values()), 0)

    def test_billund_netto(self):
        # 118.908 (landsudligning) − 263.076 (andre udligningsordninger) = −144.168
        self.assertEqual(int(self.a["Billund"]["samlet_udligning_inkl_andre_udligningsordninger_1000kr"]), -144168)

    def test_beholder_er_skat_minus_udligning(self):
        for r in self.n.values():
            self.assertAlmostEqual(float(r["beholder_af_100kr"]),
                                   float(r["skat_af_100kr"]) - float(r["udligning_af_100kr"]), delta=0.011)
            self.assertGreater(float(r["beholder_af_100kr"]), 0, r["kommune"])

    def test_udgiftsindeks_vejet_gns_100(self):
        d = sum(int(r["nettodrift_budget2026_1000kr"]) for r in self.n.values())
        vejet = sum(float(r["udgift_ift_behov_indeks"]) * int(r["nettodrift_budget2026_1000kr"]) for r in self.n.values()) / d
        self.assertTrue(90 < vejet < 110)


if __name__ == "__main__":
    unittest.main()
