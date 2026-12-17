# -*- coding: utf-8 -*-
"""Regression tests for brandy style detection (XO mislabeling fix)."""
from __future__ import annotations

import unittest

from brandy_shared import detect_age_tier, detect_style_region, estimate_quality, extract_age


class DetectStyleRegionTests(unittest.TestCase):
    def test_non_cognac_xo_labels_stay_in_category(self) -> None:
        cases = {
            "Stock 84 XO": "brandy-italian",
            "Badel Vinjak XO / Prima": "vinjak",
            "Christian Drouin XO Calvados": "calvados",
            "Janneau XO Grand Armagnac": "armagnac",
            "Boulard Calvados Pays d Auge XO": "calvados",
            "Asbach Selection Extra Old 21 Jears": "brandy-german",
        }
        for name, expected_style in cases.items():
            style, *_ = detect_style_region(name)
            self.assertEqual(style, expected_style, msg=name)

    def test_cognac_xo_still_detected(self) -> None:
        cases = [
            "Hennessy XO Cognac",
            "Martell XO Extra Old Cognac",
            "Camus XO Intensely Aromatic Cognac",
            "Hine Antique XO",
            "Hennessy PARADIS Rare Cognac",
        ]
        for name in cases:
            style, *_ = detect_style_region(name)
            self.assertEqual(style, "cognac-xo", msg=name)

    def test_jerez_brandy_unchanged(self) -> None:
        style, *_ = detect_style_region("Carlos I Solera Gran Reserva")
        self.assertEqual(style, "brandy-de-jerez")

    def test_armagnac_producers_detected(self) -> None:
        cases = {
            "Darroze Les Grands Assemblages 8": "armagnac",
            "Delord 15 Ans Bas-Armagnac": "armagnac",
            "Baron de Sigognac 10 Ans": "armagnac",
        }
        for name, expected_style in cases.items():
            style, *_ = detect_style_region(name)
            self.assertEqual(style, expected_style, msg=name)

    def test_cognac_producers_detected(self) -> None:
        cases = {
            "Pierre Ferrand 1840 Réserve": "cognac-vsop",
            "Gautier XO": "cognac-xo",
        }
        for name, expected_style in cases.items():
            style, *_ = detect_style_region(name)
            self.assertEqual(style, expected_style, msg=name)

    def test_vs_not_confused_with_vsop(self) -> None:
        style, *_ = detect_style_region("Camus VERY SPECIAL Intensely Aromatic Cognac")
        self.assertEqual(style, "cognac-vs")


class DetectAgeTierTests(unittest.TestCase):
    def test_french_ans_age_statement(self) -> None:
        for name in (
            "Darroze Grand Assemblage 40 ans Bas-Armagnac",
            "Delord 15 Ans Bas-Armagnac",
            "Baron de Sigognac 20 ans",
        ):
            self.assertEqual(detect_age_tier(name), "nas", msg=name)

    def test_extract_age_french_ans_and_singular_an(self) -> None:
        self.assertEqual(extract_age("Darroze Grand Assemblage 12 ans"), 12)
        self.assertEqual(extract_age("Sample 1 an brandy"), 1)
        self.assertEqual(extract_age("Darroze Les Grands Assemblages 8"), 8)

    def test_darroze_assemblage_estimates_scale_with_age(self) -> None:
        scores = []
        for years, price in ((12, 70.0), (20, 95.0), (30, 117.0)):
            name = f"Darroze Grand Assemblage {years} ans"
            tier = detect_age_tier(name)
            q = estimate_quality(name, price, "armagnac", "armagnac", tier, None)
            scores.append(q)
        self.assertLess(scores[0], scores[1])
        self.assertLess(scores[1], scores[2])
        self.assertLessEqual(max(scores), 7.8)


if __name__ == "__main__":
    unittest.main()
