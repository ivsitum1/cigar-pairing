#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Provenance + Bayesian calibration for rum/brandy catalog quality scores.

Reads optional scripts/output/rumratings_raw.json (never fabricates community data).
Honours scripts/data/youtube/rum_enrichments.json as youtube-curated tier.

  python scripts/calibrate-drink-catalog-quality.py --apply
  python scripts/calibrate-drink-catalog-quality.py --check
"""
from __future__ import annotations

import argparse
import json
import statistics
import sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "src" / "data"
RULES = HERE / "data" / "drink_catalog_quality_rules.json"
ENRICH = HERE / "data" / "youtube" / "rum_enrichments.json"
NEUTRAL = HERE / "neutral_overrides.json"
RAW_RR = HERE / "output" / "rumratings_raw.json"
ALIASES = DATA / "drinkIdAliases.json"

BRANDY_STYLE_ANCHOR = "cognac-xo"
COMMUNITY_M = 20
YOUTUBE_M = 15
CURATED_M = 12


def load_json(path: Path) -> dict | list:
    return json.loads(path.read_text(encoding="utf-8"))


def bayesian(n: float, ext: float, prior: float, m: float) -> float:
    return round((n * ext + m * prior) / (n + m), 2)


def detect_base_tier(d: dict, youtube_ids: set[str], neutral_q: set[str]) -> str:
    src = (d.get("additiveSource") or "").strip()
    if "Drinx ingest heuristika" in src or "Heuristika — nije lab" in (d.get("additiveDetail") or {}).get("en", ""):
        return "heuristic"
    if d["id"] in youtube_ids and d["id"] in neutral_q:
        return "youtube-curated"
    if d["id"] in youtube_ids:
        return "youtube-curated"
    if "Excel MASTER" in src or d["id"] in neutral_q:
        return "curated"
    if any(x in src for x in ("Systembolaget", "Fat Rum Pirate", "Alko lab", "Rum Revelations", "AOC zakon")):
        return "curated"
    if d.get("profileEstimated"):
        return "heuristic"
    return "curated"


def community_match(
    drink: dict,
    community: list[dict],
    aliases: dict[str, str] | None,
) -> dict | None:
    from rumratings_shared import community_match_for_catalog  # noqa: WPS433

    return community_match_for_catalog(drink, community, aliases=aliases)


def editorial_score(d: dict) -> float | None:
    q = d.get("qualityScoreEditorial")
    if q is not None:
        return float(q)
    q = d.get("qualityScore")
    return float(q) if q is not None else None


def style_medians(
    drinks: list[dict],
    youtube_ids: set[str],
    neutral_q: set[str],
) -> dict[str, float]:
    """Medians from editorial tiers/scores only — stable across community re-runs."""
    buckets: dict[str, list[float]] = {}
    for d in drinks:
        tier = detect_base_tier(d, youtube_ids, neutral_q)
        if tier == "heuristic":
            continue
        q = editorial_score(d)
        if q is None:
            continue
        buckets.setdefault(d.get("style") or "other", []).append(q)
    return {s: statistics.median(v) for s, v in buckets.items() if v}


def apply_calibration(
    drinks: list[dict],
    *,
    category: str,
    youtube_ids: set[str],
    neutral_q: set[str],
    community: list[dict],
    rules: dict,
    today: str,
) -> bool:
    changed = False
    score_fixes = rules.get("scoreFixes") or {}
    url_fixes = rules.get("urlFixes") or {}
    series = set(rules.get("seriesOverview") or [])
    rr_aliases: dict[str, str] = dict(rules.get("rumratingsAliases") or {})

    style_priors = style_medians(drinks, youtube_ids, neutral_q)
    anchor_median = style_priors.get(BRANDY_STYLE_ANCHOR)
    if anchor_median is None and style_priors:
        anchor_median = statistics.median(style_priors.values())

    for d in drinks:
        rid = d["id"]
        if rid in score_fixes:
            new_q = score_fixes[rid]
            if d.get("qualityScore") != new_q:
                d["qualityScore"] = new_q
                changed = True

        if rid in url_fixes:
            new_url = url_fixes[rid]
            if d.get("priceUrl") != new_url:
                d["priceUrl"] = new_url
                changed = True

        if rid in series:
            if not d.get("seriesOverview"):
                d["seriesOverview"] = True
                changed = True

        # Frozen urednički prior (prije RumRatings shrinkage) — idempotent na --check.
        if rid in score_fixes:
            editorial = float(score_fixes[rid])
        elif d.get("qualityScoreEditorial") is not None:
            editorial = float(d["qualityScoreEditorial"])
        else:
            editorial = float(d.get("qualityScore") or 6.0)
        if d.get("qualityScoreEditorial") != editorial:
            d["qualityScoreEditorial"] = editorial
            changed = True

        base_tier = detect_base_tier(d, youtube_ids, neutral_q)
        prior = editorial
        style_prior = style_priors.get(d.get("style") or "other", prior)

        ext_rating = None
        votes = None
        tier = base_tier
        catalog_q = editorial
        if category == "rum" and community:
            hit = community_match(d, community, rr_aliases)
            if hit:
                ext_rating = float(hit["rating"])
                votes = int(hit.get("votes") or 0)
                if base_tier == "youtube-curated":
                    prior_blend = bayesian(1, prior, style_prior, YOUTUBE_M)
                    blended = bayesian(votes, ext_rating, prior_blend, COMMUNITY_M)
                    tier = "blended"
                elif base_tier == "curated":
                    blended = bayesian(votes, ext_rating, prior, COMMUNITY_M)
                    tier = "blended"
                else:
                    blended = bayesian(votes, ext_rating, style_prior, COMMUNITY_M)
                    tier = "community"
                catalog_q = blended

        # Pairing ostaje na uredničkom within-style prioru; Katalog na catalog_q.
        if d.get("qualityScore") != editorial:
            d["qualityScore"] = editorial
            changed = True

        meta: dict = {
            "qualitySource": tier,
            "externalRating": ext_rating,
            "reviewCount": votes,
            "qualityUpdatedAt": rules.get("qualityUpdatedAt") or today,
        }
        if tier == "youtube-curated":
            meta["sourceNote"] = rules.get("youtubeChannelNote")
        elif d.get("sourceNote") is not None:
            meta["sourceNote"] = None

        cat_q = catalog_q
        if category == "brandy" and cat_q is not None and anchor_median is not None:
            style_med = style_priors.get(d.get("style") or "other", anchor_median)
            offset = style_med - anchor_median
            calibrated = round(float(cat_q) - offset, 2)
            if tier == "heuristic" and ext_rating is None:
                calibrated = min(calibrated, anchor_median + 0.8)
            if d.get("catalogQualityScore") != calibrated:
                d["catalogQualityScore"] = calibrated
                changed = True
        elif category == "rum" and cat_q is not None:
            calibrated = float(cat_q)
            if tier == "heuristic" and ext_rating is None:
                calibrated = min(calibrated, 7.8)
            if d.get("catalogQualityScore") != calibrated:
                d["catalogQualityScore"] = calibrated
                changed = True

        for k, v in meta.items():
            if d.get(k) != v:
                d[k] = v
                changed = True

    return changed


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if not args.apply and not args.check:
        parser.error("use --apply or --check")

    rules = load_json(RULES)
    enrich = load_json(ENRICH)
    youtube_ids = set((enrich.get("enrichments") or {}).keys())
    neutral = load_json(NEUTRAL)
    neutral_q = set()
    for bucket in ("rums", "brandies"):
        for rid, fields in (neutral.get(bucket) or {}).items():
            if isinstance(fields, dict) and "qualityScore" in fields:
                neutral_q.add(rid)

    community: list[dict] = []
    if RAW_RR.is_file():
        community = [c for c in load_json(RAW_RR) if c.get("rating")]

    today = date.today().isoformat()
    changed = False
    for fname, cat in (("rums.json", "rum"), ("brandies.json", "brandy")):
        path = DATA / fname
        drinks = load_json(path)
        if apply_calibration(
            drinks,
            category=cat,
            youtube_ids=youtube_ids,
            neutral_q=neutral_q,
            community=community,
            rules=rules,
            today=today,
        ):
            changed = True
            if args.apply:
                path.write_text(json.dumps(drinks, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    if args.check:
        if changed:
            print("calibrate-drink-catalog-quality: would change data", file=sys.stderr)
            return 1
        print("calibrate-drink-catalog-quality: ok")
        return 0

    print("calibrate-drink-catalog-quality: applied" if changed else "unchanged")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())