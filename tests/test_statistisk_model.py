"""Test af den statistiske model (scripts/statistisk_model.py).

Kør: python -m unittest discover tests
Tjekker kun det, der altid skal holde: 98 kommuner, og at forskellen til loven
summer til ca. 0 (modellen flytter penge mellem kommuner, men skaber ingen).
"""

import csv
import unittest
from pathlib import Path

ROD = Path(__file__).resolve().parent.parent
FIL = ROD / "data" / "statistisk-model-2027.csv"
NETTODRIFT = ROD / "data" / "nettodrift-budget-2026.csv"


class TestStatistiskModel(unittest.TestCase):
    def test_nettodrift_98_kommuner(self):
        with open(NETTODRIFT, encoding="utf-8") as f:
            self.assertEqual(len(list(csv.DictReader(f))), 98)

    def test_summer_til_nul(self):
        with open(FIL, encoding="utf-8") as f:
            raekker = list(csv.DictReader(f))
        self.assertEqual(len(raekker), 98)
        for model in ("A", "B"):
            s = sum(float(r[f"model{model}_forskel_mio"]) for r in raekker)
            self.assertLess(abs(s), 5, f"Model {model} summer til {s} mio.")


if __name__ == "__main__":
    unittest.main()
