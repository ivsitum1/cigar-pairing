# -*- coding: utf-8 -*-
"""Scrape Vivat fina vina spirits (WooCommerce Store API) for HR shop gap scan."""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent

# ids from https://www.vivat-finavina.hr/wp-json/wc/store/v1/products/categories
VIVAT_SPIRIT_CATEGORIES: list[tuple[str, str]] = [
    ("5157", "whisky"),
    ("4349", "rum"),
    ("4242", "brandy"),
    ("3975", "spirits"),
]


def _wc_scraper():
    name = "scrape_drink_shop_listings_lib"
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(
        name, HERE / "scrape-drink-shop-listings.py"
    )
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def scrape_vivat() -> list[dict]:
    sdl = _wc_scraper()
    print("vivat-finavina.hr …", flush=True)
    rows = sdl.scrape_wc_store(
        "https://www.vivat-finavina.hr",
        "vivat",
        VIVAT_SPIRIT_CATEGORIES,
    )
    kept: list[dict] = []
    seen: set[str] = set()
    for it in rows:
        name = it.get("name") or ""
        if sdl.MINI_RE.search(name):
            continue
        url = (it.get("url") or "").split("?")[0]
        if not url or url in seen:
            continue
        if "boca nije u kompletu" in name.lower():
            continue
        seen.add(url)
        cat = it.get("category") or "spirits"
        if cat == "spirits":
            low = name.lower()
            if "cognac" in low or "armagnac" in low or "brandy" in low or "vinjak" in low:
                cat = "brandy"
            elif "rum" in low or "rhum" in low:
                cat = "rum"
            elif "whisk" in low or "bourbon" in low:
                cat = "whisky"
            elif "gin" in low:
                cat = "gin"
        kept.append({**it, "category": cat, "shopLabel": "vivat-finavina.hr"})
    print(f"  vivat total {len(kept)}", flush=True)
    return kept