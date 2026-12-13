#!/usr/bin/env python3
"""CI gate: gift spirit data stays free of suspect prices and cognac-vs mislabels."""
from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

APP = Path(__file__).resolve().parent.parent
BRANDIES = APP / "src" / "data" / "brandies.json"
RUMS = APP / "src" / "data" / "rums.json"


class GiftSpiritsCatalogTest(unittest.TestCase):
    def test_cognac_vsop_not_marked_vs(self) -> None:
        brandies = json.loads(BRANDIES.read_text(encoding="utf-8"))
        bad = []
        for d in brandies:
            if d.get("style") != "cognac-vs":
                continue
            n = d["name"].lower()
            if re.search(r"vsop|v\.s\.o\.p|\bxo\b|x\.o\.|1738", n):
                bad.append(d["id"])
        self.assertEqual(bad, [])

    def test_no_sub_eur_premium_hr_prices(self) -> None:
        for path in (BRANDIES, RUMS):
            for d in json.loads(path.read_text(encoding="utf-8")):
                if not d.get("shopHR") or not d.get("pairable"):
                    continue
                pe = d.get("priceEUR")
                if not pe or d.get("priceUnreliable"):
                    continue
                mid = (pe["min"] + pe["max"]) / 2
                q = d.get("qualityScore") or 0
                if q >= 7.5 and mid < 12:
                    self.fail(f"{d['id']} has implausible HR price {mid} EUR for score {q}")


if __name__ == "__main__":
    unittest.main()