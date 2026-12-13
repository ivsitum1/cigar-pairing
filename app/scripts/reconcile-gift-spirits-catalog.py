#!/usr/bin/env python3
"""Refresh brandy/rum gift-catalog fields: styles, gift-box flags, suspect prices.

Usage:
  python3 scripts/reconcile-gift-spirits-catalog.py --check
  python3 scripts/reconcile-gift-spirits-catalog.py --apply
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
from pathlib import Path

APP = Path(__file__).resolve().parent.parent
DATA = APP / "src" / "data"
sys.path.insert(0, str(APP / "scripts"))

from brandy_shared import detect_style_region, estimate_quality, detect_age_tier  # noqa: E402

BRANDIES = DATA / "brandies.json"
RUMS = DATA / "rums.json"
ALIASES = DATA / "drinkIdAliases.json"

GIFT_BOX = re.compile(r"u poklon kutij|gift\s*box|in giftbox", re.I)
MINI = re.compile(
    r"(?:\b0\s*[,.]\s*0[1-5]\s*l\b|\b50\s*ml\b|\b5\s*cl\b|\d\s*x\s*0[.,]0[1-5]\b)",
    re.I,
)

PRICE_FIXES: dict[str, float | None] = {
    "rum-zacapa-centenario-23": 69.0,
    "rum-zacapa-30-aniversario": None,
    "br-frapin-vsop-grande-champagne": None,
    "br-hennessy-v-s-o-p": None,
}

STYLE_BODY: dict[str, int] = {
    "cognac-vs": 2,
    "cognac-vsop": 3,
    "cognac-xo": 4,
}


def clean_name(name: str) -> str:
    return html.unescape(name or "")


def _parse_liter_token(raw: str) -> float:
    normalized = raw.replace(",", ".")
    if re.fullmatch(r"0\d+", normalized) and "." not in normalized:
        return float(f"0.{normalized[1:]}")
    return float(normalized)


def volume_liters(d: dict) -> float | None:
    hay = f"{d.get('name', '')} {d.get('priceUrl') or ''}"
    m = re.search(r"\b(\d+[.,]?\d*)\s*l\b", hay, re.I)
    if m:
        return _parse_liter_token(m.group(1))
    return None


def price_suspect(d: dict) -> bool:
    pe = d.get("priceEUR")
    if not pe:
        return True
    mid = (pe["min"] + pe["max"]) / 2
    if mid < 3:
        return True
    name = d.get("name", "").lower()
    vol = volume_liters(d) or 0.7
    if vol >= 0.35 and mid / vol < 4:
        return True
    style = d.get("style", "")
    if style.startswith("cognac"):
        if "xo" in style or re.search(r"\bxo\b", name):
            return mid < 20
        if "vsop" in style or re.search(r"vsop|1738", name):
            return mid < 10
        return mid < 8
    if d.get("category") == "rum" and (re.search(r"\d{2}\s*yo", name) or "aniversario" in name):
        return mid < 18
    q = d.get("qualityScore") or 0
    if q >= 8 and mid < 12:
        return True
    if (
        d.get("id") == "rum-zacapa-centenario-23"
        and style == "solera"
        and "zacapa" in name
        and mid > 200
    ):
        return True
    return False


def refresh_brandy(record: dict) -> bool:
    changed = False
    name = clean_name(record.get("name", ""))
    if name != record.get("name"):
        record["name"] = name
        changed = True

    if GIFT_BOX.search(name):
        if not record.get("hasGiftBox"):
            record["hasGiftBox"] = True
            changed = True
        if record.get("meta"):
            del record["meta"]
            changed = True

    style, region, body, sweet, tags = detect_style_region(name)
    if style.startswith("cognac"):
        body = STYLE_BODY.get(style, body)
        if record.get("style") != style:
            record["style"] = style
            changed = True
        if record.get("body") != body:
            record["body"] = body
            changed = True
        cur_region = record.get("region") or ""
        if cur_region != region and (
            not cur_region or cur_region == "Cognac, Francuska" or "," not in cur_region
        ):
            record["region"] = region
            changed = True

    rid = record["id"]
    if rid in PRICE_FIXES:
        fix = PRICE_FIXES[rid]
        if fix is None:
            if record.get("priceEUR") is not None:
                record["priceEUR"] = None
                changed = True
            if not record.get("priceUnreliable"):
                record["priceUnreliable"] = True
                changed = True
        else:
            newp = {"min": fix, "max": fix}
            if record.get("priceEUR") != newp:
                record["priceEUR"] = newp
                changed = True
            if record.get("priceUnreliable"):
                del record["priceUnreliable"]
                changed = True

    if MINI.search(name) or (volume_liters(record) or 1) < 0.35:
        if record.get("pairable"):
            record["pairable"] = False
            changed = True
        if not record.get("priceUnreliable"):
            record["priceUnreliable"] = True
            changed = True

    suspect = price_suspect(record)
    if suspect and not record.get("priceUnreliable"):
        record["priceUnreliable"] = True
        if record.get("priceEUR") and rid not in PRICE_FIXES:
            record["priceEUR"] = None
        changed = True
    elif not suspect and record.get("priceUnreliable") and rid not in PRICE_FIXES:
        del record["priceUnreliable"]
        changed = True

    return changed


def refresh_rum(record: dict) -> bool:
    changed = False
    name = clean_name(record.get("name", ""))
    if name != record.get("name"):
        record["name"] = name
        changed = True
    if GIFT_BOX.search(name):
        if not record.get("hasGiftBox"):
            record["hasGiftBox"] = True
            changed = True
        if record.get("meta"):
            del record["meta"]
            changed = True

    rid = record["id"]
    if rid in PRICE_FIXES:
        fix = PRICE_FIXES[rid]
        if fix is None:
            if record.get("priceEUR") is not None:
                record["priceEUR"] = None
                changed = True
            if not record.get("priceUnreliable"):
                record["priceUnreliable"] = True
                changed = True
        else:
            newp = {"min": fix, "max": fix}
            if record.get("priceEUR") != newp:
                record["priceEUR"] = newp
                changed = True

    suspect = price_suspect(record)
    if suspect and rid not in PRICE_FIXES:
        if not record.get("priceUnreliable"):
            record["priceUnreliable"] = True
            changed = True
        if record.get("priceEUR"):
            record["priceEUR"] = None
            changed = True
    elif not suspect and record.get("priceUnreliable") and rid not in PRICE_FIXES:
        del record["priceUnreliable"]
        changed = True

    return changed


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if not args.apply and not args.check:
        parser.error("use --apply or --check")

    brandies = json.loads(BRANDIES.read_text(encoding="utf-8"))
    rums = json.loads(RUMS.read_text(encoding="utf-8"))
    changed = False
    for rec in brandies:
        if refresh_brandy(rec):
            changed = True
    for rec in rums:
        if refresh_rum(rec):
            changed = True

    if args.check:
        if changed:
            print("reconcile-gift-spirits-catalog: catalog would change", file=sys.stderr)
            return 1
        print("reconcile-gift-spirits-catalog: ok")
        return 0

    if changed:
        BRANDIES.write_text(json.dumps(brandies, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        RUMS.write_text(json.dumps(rums, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("reconcile-gift-spirits-catalog: applied" if changed else "unchanged")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())