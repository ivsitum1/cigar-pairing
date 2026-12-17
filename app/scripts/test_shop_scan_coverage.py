# -*- coding: utf-8 -*-
"""Regression: evaluation CSV bottles are visible to the HR shop gap scan."""
from __future__ import annotations

import importlib.util
import json
import unittest
from pathlib import Path

_SPEC = importlib.util.spec_from_file_location(
    "sg",
    Path(__file__).resolve().parent / "scan-drink-shop-gaps.py",
)
sg = importlib.util.module_from_spec(_SPEC)
assert _SPEC.loader is not None
_SPEC.loader.exec_module(sg)

FIXTURES = Path(__file__).resolve().parent / "data" / "shop_scan_eval_listings.json"


class ShopScanCoverageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.fixtures = json.loads(FIXTURES.read_text(encoding="utf-8"))

    def test_vivat_in_shop_roster(self) -> None:
        self.assertIn("vivat", sg.ALL_SHOPS)

    def test_finestvari_and_drinx_in_shop_roster(self) -> None:
        self.assertIn("finestvari", sg.ALL_SHOPS)
        self.assertIn("drinx", sg.ALL_SHOPS)
        self.assertEqual(sg.SHOP_LABEL["finestvari"], "finestvari.hr")
        self.assertEqual(sg.SHOP_LABEL["drinx"], "drinx.hr")

    def test_shop_from_url_finestvari_and_vivat(self) -> None:
        self.assertEqual(
            sg.shop_from_url("https://finestvari.hr/proizvod/foo/"),
            "finestvari",
        )
        self.assertEqual(
            sg.shop_from_url("https://www.vivat-finavina.hr/proizvod/bar/"),
            "vivat",
        )
        self.assertEqual(
            sg.shop_from_url("https://drinx.hr/shop/rum-1/foo-123"),
            "drinx",
        )

    def test_mark_xxiv_not_trapped_in_weak_ecs_tier_c(self) -> None:
        """ECS keyword alone without a lineup parent must stay tier D (staging)."""
        fix = next(f for f in self.fixtures if f["id"] == "rum-foursquare-mark-xxiv")
        listing = fix["listing"]
        row = sg.classify_listing(
            listing,
            known_urls=set(),
            by_url={},
            indexed=[],
            new_urls={sg.normalize_url(listing["url"])},
            min_score=0.88,
        )
        self.assertIsNotNone(row)
        self.assertEqual(row["tier"], "D")
        self.assertNotIn("ecsHint", row)

    def test_csv_bottle_listings_classify(self) -> None:
        for fix in self.fixtures:
            row = sg.classify_listing(
                fix["listing"],
                known_urls=set(),
                by_url={},
                indexed=[],
                new_urls=set(),
                min_score=0.88,
            )
            self.assertIsNotNone(row, msg=fix["id"])
            self.assertIn(
                row["tier"],
                fix.get("expectedTiers", ["A", "B", "C", "D"]),
                msg=fix["id"],
            )


if __name__ == "__main__":
    unittest.main()