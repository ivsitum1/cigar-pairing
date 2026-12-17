# -*- coding: utf-8 -*-
"""Unit tests for catalog quality calibration rules."""
from __future__ import annotations

import unittest

from drink_catalog_calibration_lib import (
    brandy_catalog_score,
    damp_brandy_style_offset,
    rum_community_catalog_score,
)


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


if __name__ == "__main__":
    unittest.main()