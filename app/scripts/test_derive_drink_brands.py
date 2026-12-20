#!/usr/bin/env python3
"""Unit tests for drink brand derivation heuristics."""
from __future__ import annotations

import importlib.util
import unittest
from pathlib import Path

_ROOT = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location(
    "derive_drink_brands",
    _ROOT / "derive-drink-brands.py",
)
ddb = importlib.util.module_from_spec(_spec)
assert _spec.loader is not None
_spec.loader.exec_module(ddb)


class DeriveDrinkBrandsTest(unittest.TestCase):
    def test_lcp_same_house(self) -> None:
        names = {
            "a": "Ardbeg Corryvreckan",
            "b": "Ardbeg Uigeadail",
        }
        brands = ddb.derive_all(names)
        self.assertEqual(brands["a"], "Ardbeg")
        self.assertEqual(brands["b"], "Ardbeg")

    def test_royal_salute_not_collapsed(self) -> None:
        names = {
            "a": "Royal Salute 21 godina",
            "b": "Royal Salute 21 (Chivas)",
            "c": "Royal Lochnagar 12 Single malt",
            "d": "Royal Tokaji Essencia",
        }
        brands = ddb.derive_all(names)
        self.assertEqual(brands["a"], "Royal Salute")
        self.assertEqual(brands["c"], "Royal Lochnagar")
        self.assertEqual(brands["d"], "Royal Tokaji")

    def test_descriptor_prefix_ron(self) -> None:
        names = {
            "a": "SELECCION 1992 Ron Malteco",
            "b": "Solera Ron Quorhum 12 Anos",
        }
        brands = ddb.derive_all(names)
        self.assertEqual(brands["a"], "Ron Malteco")
        self.assertEqual(brands["b"], "Ron Quorhum")

    def test_tequila_style_prefix(self) -> None:
        names = {
            "a": "Reposado 1800 Tequila",
            "b": "Reposado Bambarria",
            "c": "Blanco Codigo 1530",
        }
        brands = ddb.derive_all(names)
        self.assertEqual(brands["a"], "1800 Tequila")
        self.assertEqual(brands["b"], "Bambarria")
        self.assertEqual(brands["c"], "Codigo 1530")

    def test_single_malt_trailing_producer(self) -> None:
        names = {
            "a": "Single malt Mizunara Cask Matsui",
            "b": "Single malt Sakura Cask Matsui",
            "c": "TRIPLE CASK Macallan 12 Years Old",
        }
        brands = ddb.derive_all(names)
        self.assertEqual(brands["a"], "Matsui")
        self.assertEqual(brands["b"], "Matsui")
        self.assertEqual(brands["c"], "Macallan")

    def test_inverted_shop_title(self) -> None:
        names = {
            "a": "Orange Kiss Brockmans",
            "b": "London Dry Gin Berryshka",
        }
        brands = ddb.derive_all(names)
        self.assertEqual(brands["a"], "Brockmans")
        self.assertEqual(brands["b"], "Berryshka")

    def test_spirit_category_then_house(self) -> None:
        names = {
            "a": "Cognac Leyrat X.O. Hors D'Âge",
            "b": "Calvados Château du Breuil Réserve des Seigneurs XO",
        }
        brands = ddb.derive_all(names)
        self.assertEqual(brands["a"], "Leyrat")
        self.assertIn("Breuil", brands["b"])

    def test_the_prefix_brand(self) -> None:
        names = {
            "a": "The Kraken Black Spiced",
            "b": "The Real McCoy 12",
            "c": "The Demon's Share 12y",
        }
        brands = ddb.derive_all(names)
        self.assertEqual(brands["a"], "The Kraken")
        # LCP drži tri riječi kad druga riječ čini dio registriranog imena.
        self.assertEqual(brands["b"], "The Real McCoy")
        self.assertEqual(brands["c"], "The Demon's Share")

    def test_finest_trailing_possessive_reserve(self) -> None:
        names = {
            "a": "Finest St. Lucia Chairman's Reserve 1931",
        }
        brands = ddb.derive_all(names)
        self.assertEqual(brands["a"], "Chairman's Reserve")

    def test_solera_leading_chunk_drops_age_words(self) -> None:
        names = {
            "a": "Solera Ophyum 23 Anos",
        }
        brands = ddb.derive_all(names)
        self.assertEqual(brands["a"], "Ophyum")


if __name__ == "__main__":
    unittest.main()