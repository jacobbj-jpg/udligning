"""Test af historikken 2021-2027 (data/udligning-historik-2021-2027.csv).

Kør: python -m unittest discover tests
"""

import csv
import unittest
from pathlib import Path

ROD = Path(__file__).resolve().parent.parent
HIST = ROD / "data" / "udligning-historik-2021-2027.csv"
DATA = ROD / "data" / "udligning-2027.csv"


class TestHistorik(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(HIST, encoding="utf-8") as f:
            cls.r = {x["kommune"]: x for x in csv.DictReader(f)}

    def test_98_kommuner(self):
        self.assertEqual(len(self.r), 98)

    def test_hvert_aar_summer_til_0(self):
        for a in range(2021, 2028):
            self.assertEqual(sum(int(x[f"samlet_{a}_1000kr"]) for x in self.r.values()), 0, a)

    def test_2027_passer_med_datafilen(self):
        with open(DATA, encoding="utf-8") as f:
            for x in csv.DictReader(f):
                self.assertEqual(int(float(x["samlet_udligning_1000kr"])), int(self.r[x["kommune"]]["samlet_2027_1000kr"]))


if __name__ == "__main__":
    unittest.main()
