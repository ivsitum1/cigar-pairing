# -*- coding: utf-8 -*-
"""Unit tests for catalog quality calibration rules."""
from __future__ import annotations

import unittest

import importlib.util
import pathlib

from drink_catalog_calibration_lib import (
    BRANDY_HEURISTIC_CAP,
    WHISKY_HEURISTIC_CAP,
    brandy_catalog_score,
    damp_brandy_style_offset,
    damp_whisky_style_offset,
    rum_community_catalog_score,
    whisky_catalog_score,
)

_spec = importlib.util.spec_from_file_location(
    "calibrate_drink_catalog_quality",
    pathlib.Path(__file__).resolve().parent / "calibrate-drink-catalog-quality.py",
)
_cal = importlib.util.module_from_spec(_spec)
assert _spec.loader is not None
_spec.loader.exec_module(_cal)
detect_base_tier = _cal.detect_base_tier


class BrandyCalibrationTests(unittest.TestCase):
    def test_high_editorial_damps_negative_offset_inflation(self) -> None:
        # Armagnac median below cognac-xo → offset negative → old code added ~0.85.
        offset = -0.85
        editorial = 9.0
        damped = damp_brandy_style_offset(offset, editorial, "curated")
        self.assertLess(abs(damped), 0.15)
        score = brandy_catalog_score(
            9.0,
            editorial,
            offset,
            "curated",
            anchor_median=8.0,
            ext_rating=None,
        )
        self.assertLessEqual(score, 9.2)
        self.assertGreaterEqual(score, 8.95)

    def test_curated_ceiling(self) -> None:
        score = brandy_catalog_score(
            9.6,
            8.0,
            -1.0,
            "curated",
            anchor_median=7.0,
            ext_rating=None,
        )
        self.assertLessEqual(score, 8.2)

    def test_vinjak_heuristic_low_editorial_not_inflated(self) -> None:
        offset = -2.85  # vinjak median vs cognac-xo anchor (catalog snapshot)
        damped = damp_brandy_style_offset(offset, 6.0, "heuristic")
        self.assertGreaterEqual(damped, -0.12)
        score = brandy_catalog_score(
            6.0,
            6.0,
            offset,
            "heuristic",
            anchor_median=8.35,
            ext_rating=None,
        )
        self.assertLessEqual(score, BRANDY_HEURISTIC_CAP)
        self.assertLess(score, 7.0)

    def test_brandy_heuristic_cap(self) -> None:
        score = brandy_catalog_score(
            8.5,
            8.0,
            0.0,
            "heuristic",
            anchor_median=8.0,
            ext_rating=None,
        )
        self.assertLessEqual(score, BRANDY_HEURISTIC_CAP)


class RumCalibrationTests(unittest.TestCase):
    def test_curated_community_floor(self) -> None:
        # Clement VSOP–like disagreement
        blended, tier = rum_community_catalog_score(8.5, 6.6, 229, "curated", 7.0)
        self.assertEqual(tier, "blended")
        self.assertGreaterEqual(blended, 7.35)
        self.assertLess(blended, 8.0)

    def test_youtube_tier_uses_editorial_not_style_prior(self) -> None:
        blended, tier = rum_community_catalog_score(8.5, 6.6, 229, "youtube-curated", 6.0)
        self.assertEqual(tier, "blended")
        self.assertGreaterEqual(blended, 7.35)


class WhiskyCalibrationTests(unittest.TestCase):
    def test_world_low_editorial_gets_smaller_boost_than_bourbon(self) -> None:
        anchor = 7.5
        off_world = 5.7 - anchor
        off_bourbon = 6.0 - anchor
        lift_world = -damp_whisky_style_offset(off_world, 5.6, "heuristic")
        lift_bourbon = -damp_whisky_style_offset(off_bourbon, 7.2, "curated")
        self.assertLessEqual(lift_world, 0.12)
        self.assertGreater(lift_bourbon, lift_world)

    def test_heuristic_cap_without_external(self) -> None:
        score = whisky_catalog_score(
            8.2,
            8.0,
            0.0,
            "heuristic",
            anchor_median=7.5,
            ext_rating=None,
        )
        self.assertLessEqual(score, WHISKY_HEURISTIC_CAP)

    def test_curated_speyside_near_editorial(self) -> None:
        score = whisky_catalog_score(
            8.5,
            8.5,
            0.0,
            "curated",
            anchor_median=7.5,
            ext_rating=None,
        )
        self.assertEqual(score, 8.5)

    def test_curated_drinx_high_editorial_not_capped(self) -> None:
        score = whisky_catalog_score(
            9.4,
            9.4,
            0.0,
            "curated",
            anchor_median=7.5,
            ext_rating=None,
        )
        self.assertGreater(score, 7.8)

    def test_whisky_drinx_tier_curated_profile_estimated_heuristic(self) -> None:
        drinx = {
            "id": "wh-benriach-22-yo-single-malt",
            "additiveSource": "Drinx ingest heuristika",
            "profileEstimated": False,
        }
        est = {
            "id": "wh-auchentoshan-12",
            "additiveSource": "EU pravila: whisky smije samo E150a",
            "profileEstimated": True,
        }
        self.assertEqual(
            detect_base_tier(drinx, set(), set(), category="whisky"),
            "curated",
        )
        self.assertEqual(
            detect_base_tier(est, set(), set(), category="whisky"),
            "heuristic",
        )


if __name__ == "__main__":
    unittest.main()