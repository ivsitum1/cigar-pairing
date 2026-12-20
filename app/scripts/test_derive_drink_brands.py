#!/usr/bin/env python3
"""Unit tests for drink brand derivation heuristics."""
from __future__ import annotations

import importlib.util
import json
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

    def test_ivan_review_grade_not_brand(self) -> None:
        names = {"a": "V.S.O.P. Dartigalongue"}
        self.assertEqual(ddb.derive_all(names)["a"], "Dartigalongue")

    def test_ivan_review_chateau_de_two_houses(self) -> None:
        names = {
            "a": "Chateau de Beaucastel Chateauneuf-du-Pape",
            "b": "Chateau de Montifaud XO",
        }
        brands = ddb.derive_all(names)
        self.assertEqual(brands["a"], "Château de Beaucastel")
        self.assertEqual(brands["b"], "Château de Montifaud")

    def test_ivan_review_yellow_two_houses(self) -> None:
        names = {
            "a": "Yellow Spot Mitchell & Son",
            "b": "Yellow Rose OUTLAW BOURBON",
            "c": "Yellow Rose Rye",
        }
        brands = ddb.derive_all(names)
        self.assertEqual(brands["a"], "Yellow Spot")
        self.assertEqual(brands["b"], "Yellow Rose")
        self.assertEqual(brands["c"], "Yellow Rose")

    def test_ivan_review_jack_daniels_and_gentleman(self) -> None:
        names = {
            "a": "Jack Daniel's No. 7",
            "b": "Jack Daniel's Gentleman Jack",
            "c": "Gentleman Jack",
            "d": "Jack Ryan 12yo Single malt",
        }
        brands = ddb.derive_all(names)
        self.assertEqual(brands["a"], "Jack Daniel's")
        self.assertEqual(brands["b"], "Jack Daniel's")
        self.assertEqual(brands["c"], "Jack Daniel's")
        self.assertEqual(brands["d"], "Jack Ryan")

    def test_ivan_review_glen_three_distilleries(self) -> None:
        names = {
            "a": "Glen Breton 15 YO Single Malt",
            "b": "Glen Moray 12y Single Malt",
            "c": "Glen Scotia Double cask",
        }
        brands = ddb.derive_all(names)
        self.assertEqual(brands["a"], "Glen Breton")
        self.assertEqual(brands["b"], "Glen Moray")
        self.assertEqual(brands["c"], "Glen Scotia")

    def test_ivan_review_hr_origin_not_brand(self) -> None:
        names = {
            "a": "Američki Whiskey Slipknot Iowa No 9 Small batch",
        }
        self.assertEqual(ddb.derive_all(names)["a"], "Slipknot")

    def test_ivan_review_initials_and_1731(self) -> None:
        names = {
            "a": "A. H. RIISE NON PLUS ULTRA LA GALANTE",
            "b": "British West Indies XO 1731",
            "c": "Bourbon 10 YO Ablforths",
        }
        brands = ddb.derive_all(names)
        self.assertEqual(brands["a"], "A.H. Riise")
        self.assertEqual(brands["b"], "1731")
        self.assertEqual(brands["c"], "Ableforth's")

    def test_merge_the_prefers_bare_except_required(self) -> None:
        brands = {
            "a": "The Macallan",
            "b": "Macallan",
            "c": "The GlenAllachie",
            "d": "GlenAllachie",
            "e": "The Famous Grouse",
        }
        merged, pairs = ddb._merge_the_canonical(brands, {})
        vals = set(merged.values())
        self.assertEqual(vals & {"Macallan", "The Macallan"}, {"Macallan"})
        self.assertEqual(vals & {"GlenAllachie", "The GlenAllachie"}, {"GlenAllachie"})
        self.assertIn("The Famous Grouse", vals)
        self.assertGreaterEqual(pairs, 2)

    def test_no_fragment_brands_in_derived_catalog(self) -> None:
        names = {}
        data = _ROOT.parent / "src" / "data"
        for f in ddb.FILES:
            for d in json.loads((data / f"{f}.json").read_text(encoding="utf-8")):
                names[d["id"]] = ddb.clean(d.get("name", ""))
        brands = ddb.derive_all(names)
        frags = sorted({b for b in brands.values() if ddb._is_fragment_brand(b)})
        self.assertEqual(frags, [], msg=f"fragment brands: {frags[:20]}")

    def test_multi_expression_house_not_split(self) -> None:
        names = {
            "a": "Rémy Martin VSOP",
            "b": "Rémy Martin XO",
            "c": "Johnnie Walker Black Label",
            "d": "Johnnie Walker Blue Label",
            "e": "Mount Gay Eclipse",
            "f": "Mount Gay XO",
        }
        brands = ddb.derive_all(names)
        self.assertEqual(brands["a"], "Rémy Martin")
        self.assertEqual(brands["b"], "Rémy Martin")
        self.assertEqual(brands["c"], "Johnnie Walker")
        self.assertEqual(brands["d"], "Johnnie Walker")
        self.assertEqual(brands["e"], "Mount Gay")
        self.assertEqual(brands["f"], "Mount Gay")

    def test_demons_share_curly_apostrophe_keeps_required_the(self) -> None:
        names = {"a": "The Demon\u2019s Share 12y"}
        brands = ddb.derive_all(names)
        self.assertEqual(brands["a"], "The Demon\u2019s Share")
        self.assertTrue(ddb._requires_leading_the(brands["a"]))
        merged, _ = ddb._merge_the_canonical(brands, names)
        self.assertEqual(merged["a"], "The Demon\u2019s Share")

    def test_compact_initials_ah_riise(self) -> None:
        names = {
            "a": "A.H. Riise XO",
            "b": "A. H. RIISE NON PLUS ULTRA LA GALANTE",
        }
        brands = ddb.derive_all(names)
        self.assertEqual(brands["a"], "A.H. Riise")
        self.assertEqual(brands["b"], "A.H. Riise")
        self.assertTrue(ddb._is_fragment_brand("A.H."))

    def test_merge_the_keeps_standalone_the_brands(self) -> None:
        brands = {
            "a": "The London No1",
            "b": "The Peat Monster",
            "c": "The Macallan",
            "d": "Macallan",
        }
        merged, pairs = ddb._merge_the_canonical(brands, {})
        self.assertEqual(merged["a"], "The London No1")
        self.assertEqual(merged["b"], "The Peat Monster")
        self.assertEqual(merged["c"], "Macallan")
        self.assertEqual(merged["d"], "Macallan")
        self.assertEqual(pairs, 1)

    def test_the_registered_multiword_names_not_truncated(self) -> None:
        names = {
            "a": "The London No1 Sherry cask",
            "b": "The Peat Monster Blended Compass Box",
            "c": "The Six Isles Voyager",
        }
        brands = ddb.derive_all(names)
        self.assertEqual(brands["a"], "The London No1")
        self.assertEqual(brands["b"], "The Peat Monster")
        self.assertEqual(brands["c"], "The Six Isles")

    def test_hr_origin_viski_stripped(self) -> None:
        names = {
            "a": "Indijski viski Amrut Cask Strenght",
            "b": "Indijski viski Amrut Peated Single Malt",
            "c": "Indijski viski Paul John Classic Select Cask",
            "c2": "Indijski viski Paul John Peated SELECT Cask",
            "d": "Indijski viski Single Malt Edited Paul John",
            "e": "Tajvanski viski Kavalan Single malt",
            "f": "Tajvanski viski Bourbon Oak Matured Kavalan",
            "g": "Njemački viski Aureum Classic 8 yo",
        }
        brands = ddb.derive_all(names)
        self.assertEqual(brands["a"], "Amrut")
        self.assertEqual(brands["b"], "Amrut")
        self.assertEqual(brands["c"], "Paul John")
        self.assertEqual(brands["d"], "Paul John")
        self.assertEqual(brands["e"], "Kavalan")
        self.assertEqual(brands["f"], "Kavalan")
        self.assertEqual(brands["g"], "Aureum")


if __name__ == "__main__":
    unittest.main()