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
from urllib.parse import urlparse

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


SHOP_LABEL = {
    "allez": "allez.hr",
    "tipsy": "tipsy.hr",
    "cugaklik": "cugaklik.hr",
    "miva": "miva.com.hr",
    "roto": "webshop.rotodinamic.hr",
    "humidor": "humidor.hr",
    "ecuga": "ecuga.com",
}


def _listing_shop_label(it: dict) -> str | None:
    label = (
        it.get("shopLabel")
        or SHOP_LABEL.get((it.get("shop") or "").lower())
        or it.get("shop")
    )
    if label:
        return str(label)
    url = it.get("url") or ""
    host = urlparse(url).netloc.lower()
    if host.startswith("www."):
        host = host[4:]
    return host or None


def best_listing_url(
    mdl, drink: dict, listings: list[dict], verify: set[tuple[str, str]]
) -> dict | None:
    name = drink.get("name") or ""
    dt = mdl.tokens(name)
    dy = mdl.meaningful_years(name)
    best_item = None
    best_sc = 0.0
    for it in listings:
        url = it.get("url") or ""
        if not url or (name, url) not in verify:
            continue
        if mdl.is_mini_listing(it):
            continue
        price = it.get("price_eur")
        if price is not None and not mdl.is_plausible_bottle_price(drink, price):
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
            best_item = it
    if best_sc < 0.88:
        return None
    return best_item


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
    from drink_url_match import DrinkUrlVerifyError, url_matches_drink_name as _url_ok

    try:
        warm_cache(prewarm)
    except DrinkUrlVerifyError as exc:
        raise SystemExit(f"drink URL verify failed during warm_cache: {exc}") from exc

    verify = set()
    for n, u in prewarm:
        try:
            if _url_ok(n, u):
                verify.add((n, u))
        except DrinkUrlVerifyError:
            continue

    cleared = fixed = ok = skipped = 0
    changes: list[dict] = []

    for fname in FILES:
        path = DATA / fname
        rows = json.loads(path.read_text(encoding="utf-8"))
        file_changed = False
        for d in rows:
            url = d.get("priceUrl")
            if not url:
                continue
            try:
                is_verified = bool(mdl.verified_price_url(d))
            except DrinkUrlVerifyError:
                skipped += 1
                continue
            if is_verified:
                ok += 1
                continue
            try:
                mismatched = not _url_ok(d.get("name") or "", url)
            except DrinkUrlVerifyError:
                skipped += 1
                continue
            if not mismatched:
                ok += 1
                continue
            hit = best_listing_url(mdl, d, listings, verify) if listings else None
            if hit:
                new_url = hit.get("url") or ""
                label = _listing_shop_label(hit)
                pe = hit.get("price_eur")
                has_valid_price = (
                    isinstance(pe, (int, float))
                    and pe > 0
                    and mdl.is_plausible_bottle_price(d, pe)
                )
                fixed += 1
                changes.append(
                    {
                        "id": d["id"],
                        "file": fname,
                        "before": url,
                        "after": new_url,
                        "shopBefore": d.get("shopHR"),
                        "shopAfter": label or d.get("shopHR"),
                        "priceAfter": pe if has_valid_price else None,
                        "action": "fix",
                    },
                )
                if args.apply:
                    old_shop = d.get("shopHR")
                    d["priceUrl"] = new_url
                    if label:
                        d["shopHR"] = label
                    if has_valid_price:
                        d["priceEUR"] = {"min": pe, "max": pe}
                        d["priceApprox"] = False
                    elif label and label != old_shop:
                        d["priceEUR"] = None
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
        f"verified_ok={ok} fixed={fixed} cleared={cleared} skipped={skipped} "
        f"raw_listings={len(listings)} mode="
        f"{'apply' if args.apply else 'dry-run'}",
    )
    report = HERE / "output" / "reconcile_drink_price_urls.json"
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text(json.dumps({"changes": changes}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"report {report}")


if __name__ == "__main__":
    main()