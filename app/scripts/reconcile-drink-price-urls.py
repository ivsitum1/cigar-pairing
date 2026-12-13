# -*- coding: utf-8 -*-
"""Fix or clear drink priceUrl values that fail PWA slug/name verification.

Optional: re-attach from scripts/output/drink_shop_listings_raw.json when a
listing URL verifies for that drink name.

  python scripts/reconcile-drink-price-urls.py --dry-run
  python scripts/reconcile-drink-price-urls.py --apply
"""
from __future__ import annotations

import argparse
import importlib.util
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "src" / "data"
RAW = HERE / "output" / "drink_shop_listings_raw.json"

FILES = [
    "rums.json",
    "whiskies.json",
    "brandies.json",
    "gins.json",
    "tequilas.json",
    "wines.json",
    "digestifs.json",
]


def _load_mdl():
    spec = importlib.util.spec_from_file_location("mdl", HERE / "match-drink-listings.py")
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod


def load_raw() -> list[dict]:
    if not RAW.exists():
        return []
    raw = json.loads(RAW.read_text(encoding="utf-8"))
    return raw.get("items") if isinstance(raw, dict) else raw


def best_listing_url(
    mdl, drink: dict, listings: list[dict], verify: set[tuple[str, str]]
) -> str | None:
    name = drink.get("name") or ""
    dt = mdl.tokens(name)
    dy = mdl.meaningful_years(name)
    best_url = None
    best_sc = 0.0
    for it in listings:
        url = it.get("url") or ""
        if not url or (name, url) not in verify:
            continue
        it_name = it.get("name") or ""
        it_toks = mdl.tokens(it_name)
        if not mdl.years_compatible(mdl.meaningful_years(it_name), dy):
            continue
        if not mdl.listing_extras_ok(it_toks, dt):
            continue
        sc = mdl.score(it_toks, dt)
        if sc > best_sc:
            best_sc = sc
            best_url = url
    if best_sc < 0.88:
        return None
    return best_url


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    if not args.apply:
        args.dry_run = True

    mdl = _load_mdl()
    listings = load_raw()
    from drink_url_match import warm_cache

    indexed_drinks: list[dict] = []
    for fname in FILES:
        indexed_drinks.extend(json.loads((DATA / fname).read_text(encoding="utf-8")))

    prewarm: list[tuple[str, str]] = []
    for d in indexed_drinks:
        u = d.get("priceUrl") or ""
        if u:
            prewarm.append((d.get("name") or "", u))
    for d in indexed_drinks:
        name = d.get("name") or ""
        dt = mdl.tokens(name)
        dy = mdl.meaningful_years(name)
        for it in listings:
            url = it.get("url") or ""
            if not url:
                continue
            it_name = it.get("name") or ""
            it_toks = mdl.tokens(it_name)
            if not mdl.years_compatible(mdl.meaningful_years(it_name), dy):
                continue
            if not mdl.listing_extras_ok(it_toks, dt):
                continue
            if mdl.score(it_toks, dt) >= 0.88:
                prewarm.append((name, url))
    warm_cache(prewarm)
    from drink_url_match import url_matches_drink_name as _url_ok

    verify = {
        (n, u)
        for n, u in prewarm
        if _url_ok(n, u)
    }

    cleared = fixed = ok = 0
    changes: list[dict] = []

    for fname in FILES:
        path = DATA / fname
        rows = json.loads(path.read_text(encoding="utf-8"))
        file_changed = False
        for d in rows:
            url = d.get("priceUrl")
            if not url:
                continue
            if mdl.verified_price_url(d):
                ok += 1
                continue
            replacement = best_listing_url(mdl, d, listings, verify) if listings else None
            if replacement:
                fixed += 1
                changes.append(
                    {"id": d["id"], "file": fname, "before": url, "after": replacement, "action": "fix"},
                )
                if args.apply:
                    d["priceUrl"] = replacement
                    file_changed = True
            else:
                cleared += 1
                changes.append(
                    {"id": d["id"], "file": fname, "before": url, "after": None, "action": "clear"},
                )
                if args.apply:
                    d["priceUrl"] = None
                    file_changed = True
        if args.apply and file_changed:
            path.write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            print(f"wrote {fname}")

    print(
        f"verified_ok={ok} fixed={fixed} cleared={cleared} raw_listings={len(listings)} mode="
        f"{'apply' if args.apply else 'dry-run'}",
    )
    report = HERE / "output" / "reconcile_drink_price_urls.json"
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text(json.dumps({"changes": changes}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"report {report}")


if __name__ == "__main__":
    main()