# -*- coding: utf-8 -*-
"""Scrape drinx.hr spirit listings for the unified HR shop gap scan."""
from __future__ import annotations

import importlib.util
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent

# Pairing-relevant categories only (no gin/tequila noise for gap scan).
DRINX_SPIRIT_KEYS = ("rum", "whisky", "cognac", "armagnac")

SKIP_NAME_RE = re.compile(
    r"(?:miniature|minijatura|0\s*[,.]\s*0[1-5]\s*l|\b50\s*ml\b|gift\s*set|poklon)",
    re.I,
)


def _drinx_mod():
    name = "scrape_drinx_catalog_lib"
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(
        name, HERE / "scrape-drinx-catalog.py"
    )
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def scrape_drinx() -> list[dict]:
    drinx = _drinx_mod()
    print("drinx.hr …", flush=True)
    kept: list[dict] = []
    seen: set[str] = set()
    for key in DRINX_SPIRIT_KEYS:
        path = drinx.CATEGORIES.get(key)
        if not path:
            continue
        try:
            batch = drinx.scrape_category(key, path)
        except Exception as exc:  # noqa: BLE001
            print(f"  !! drinx category {key} failed: {exc}", flush=True)
            continue
        for it in batch:
            name = it.get("name") or ""
            if SKIP_NAME_RE.search(name):
                continue
            url = (it.get("url") or "").split("?")[0]
            if not url or url in seen:
                continue
            seen.add(url)
            cat = key
            if key in ("cognac", "armagnac"):
                cat = "brandy"
            elif key == "whisky":
                cat = "whisky"
            kept.append(
                {
                    "shop": "drinx",
                    "shopLabel": "drinx.hr",
                    "name": name,
                    "price_eur": it.get("price_eur"),
                    "url": url,
                    "category": cat,
                }
            )
    print(f"  drinx total {len(kept)}", flush=True)
    return kept