#!/usr/bin/env python3
"""Audit derived drink brands for known failure patterns (CI gate).

Usage:
  python3 scripts/audit_drink_brands.py
  python3 scripts/audit_drink_brands.py --check
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

_ROOT = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location(
    "derive_drink_brands",
    _ROOT / "derive-drink-brands.py",
)
ddb = importlib.util.module_from_spec(_spec)
assert _spec.loader is not None
_spec.loader.exec_module(ddb)

APP = _ROOT.parent
DATA = APP / "src" / "data"
BRANDS_JSON = DATA / "drinkBrands.json"

# Same-house multi-category (intentional).
MULTI_CATEGORY_HOUSES = {
    "Nikka", "Nonino", "Antinori", "Gaja", "Ableforth's", "AURA", "Dictador",
    "Kavalan", "Poli", "Tobermory", "Copeland", "Dingle", "FEW", "Kyrö", "Mackmyra",
    "Scapegrace", "Aura", "Big", "Cambridge", "Krauthaker", "Lustau", "Masahiro",
    "Matsui", "1689", "1731", "Drumshanbo", "MASAHIRO", "Masahiro", "Few", "FEW",
    "Berryshka",
}


def load_catalog() -> tuple[dict[str, str], dict[str, str], dict[str, str]]:
    brands = json.loads(BRANDS_JSON.read_text(encoding="utf-8")).get("brands", {})
    names: dict[str, str] = {}
    categories: dict[str, str] = {}
    for f in ddb.FILES + ["coffees"]:
        for d in json.loads((DATA / f"{f}.json").read_text(encoding="utf-8")):
            names[d["id"]] = ddb.clean(d.get("name", ""))
            categories[d["id"]] = f.rstrip("s") if f != "coffees" else "coffee"
    return brands, names, categories


def audit(brands: dict[str, str], categories: dict[str, str]) -> list[str]:
    by_brand: dict[str, list[str]] = defaultdict(list)
    for did, brand in brands.items():
        by_brand[brand].append(did)

    issues: list[str] = []

    for brand, ids in sorted(by_brand.items()):
        if ddb._is_fragment_brand(brand):
            issues.append(f"fragment brand {brand!r} ({len(ids)} bottles)")
        if brand.endswith(","):
            issues.append(f"trailing comma in brand {brand!r}")

    for brand, ids in by_brand.items():
        if brand in MULTI_CATEGORY_HOUSES or len(brand.split()) != 1:
            continue
        cats = {categories.get(i, "?") for i in ids}
        if len(cats) > 1:
            issues.append(
                f"multi-category single-word {brand!r}: {sorted(cats)} ({len(ids)} bottles)",
            )

    labels = sorted(set(brands.values()))
    for b in labels:
        if b.lower().startswith("the "):
            continue
        if f"The {b}" in labels:
            issues.append(f"duplicate The-brand split: {b!r} and {f'The {b}'!r}")

    by_identity: dict[str, set[str]] = defaultdict(set)
    for b in labels:
        by_identity[ddb._identity_slug(b)].add(b)
    for slug, variants in sorted(by_identity.items()):
        if len(variants) > 1:
            issues.append(
                f"identity slug {slug!r} has multiple labels: {sorted(variants)!r}",
            )

    the_famous = [b for b in labels if b == "The Famous"]
    if the_famous:
        issues.append("truncated whisky brand 'The Famous'")

    age_brand = [b for b in labels if re.match(r"^\d+\s*YO\b", b, re.I)]
    for b in age_brand:
        if b not in {"1731"}:
            issues.append(f"age-prefixed brand {b!r}")

    return issues


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()

    brands, _names, categories = load_catalog()
    issues = audit(brands, categories)

    if args.check:
        if issues:
            print("audit_drink_brands.py --check: failed", file=sys.stderr)
            for msg in issues:
                print(f"  {msg}", file=sys.stderr)
            return 1
        print(f"--check: {len(set(brands.values()))} brands OK")
        return 0

    for msg in issues:
        print(msg)
    print(f"\n{len(set(brands.values()))} unique brands, {len(issues)} issue(s)")
    return 1 if issues else 0


if __name__ == "__main__":
    raise SystemExit(main())