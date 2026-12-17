# -*- coding: utf-8 -*-
"""Scrape Fine stvari spirits (WooCommerce Store API) for HR shop gap scan."""
from __future__ import annotations

import importlib.util
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent

# https://finestvari.hr/wp-json/wc/store/v1/products/categories
FINESTVARI_SPIRIT_CATEGORIES: list[tuple[str, str]] = [
    ("155", "rum"),
    ("201", "rum"),
    ("128", "whisky"),
    ("158", "whisky"),
    ("159", "whisky"),
    ("130", "whisky"),
    ("142", "whisky"),
    ("160", "whisky"),
    ("141", "whisky"),
    ("132", "whisky"),
    ("202", "brandy"),
    ("148", "calvados"),
    ("186", "brandy"),
]

SKIP_NAME_RE = re.compile(
    r"(?:advent\s*calendar|adventski\s*kalendar|kalendar|"
    r"\bčaš|\bcase\b|poklon\s*paket|poklon\s*bon|koktel|vermut|"
    r"\bsake\b|pisco\b|shochu\b|"
    r"world\s+of\s+rums\s+advent)",
    re.I,
)

GIN_LIKE = re.compile(r"\bgin\b", re.I)


def _wc_scraper():
    name = "scrape_drink_shop_listings_lib_fv"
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


def scrape_finestvari() -> list[dict]:
    sdl = _wc_scraper()
    print("finestvari.hr …", flush=True)
    rows = sdl.scrape_wc_store(
        "https://finestvari.hr",
        "finestvari",
        FINESTVARI_SPIRIT_CATEGORIES,
    )
    kept: list[dict] = []
    seen: set[str] = set()
    for it in rows:
        name = it.get("name") or ""
        if sdl.MINI_RE.search(name):
            continue
        if SKIP_NAME_RE.search(name):
            continue
        url = (it.get("url") or "").split("?")[0]
        if not url or url in seen:
            continue
        if "__trashed" in url.lower():
            continue
        seen.add(url)
        cat = it.get("category") or "spirits"
        low = name.lower()
        if cat == "spirits" or cat == "brandy":
            if any(k in low for k in ("cognac", "armagnac", "brandy", "vinjak", "konjak", "armanjak")):
                cat = "brandy"
            elif "calvados" in low:
                cat = "brandy"
            elif "rum" in low or "rhum" in low:
                cat = "rum"
            elif "whisk" in low or "bourbon" in low or "rye" in low:
                cat = "whisky"
        if GIN_LIKE.search(name) and "engine" not in low:
            continue
        if "vino" in low and "vinjak" not in low:
            continue
        kept.append({**it, "category": cat, "shopLabel": "finestvari.hr"})
    print(f"  finestvari total {len(kept)}", flush=True)
    return kept