#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Provenance + Bayesian calibration for rum/brandy/whisky catalog quality scores.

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

from drink_catalog_calibration_lib import (
    BRANDY_STYLE_ANCHOR,
    WHISKY_STYLE_ANCHOR,
    brandy_catalog_score,
    rum_community_catalog_score,
    style_medians_from_drinks,
    whisky_catalog_score,
    whisky_community_catalog_score,
)

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "src" / "data"
RULES = HERE / "data" / "drink_catalog_quality_rules.json"
RUM_ENRICH = HERE / "data" / "youtube" / "rum_enrichments.json"
WHISKY_ENRICH = HERE / "data" / "youtube" / "whisky_enrichments.json"
NEUTRAL = HERE / "neutral_overrides.json"
RAW_RR = HERE / "output" / "rumratings_raw.json"
RAW_WB = HERE / "output" / "whiskybase_raw.json"

RUM_HEURISTIC_CAP = 7.8


def load_json(path: Path) -> dict | list:
    return json.loads(path.read_text(encoding="utf-8"))


def detect_base_tier(
    d: dict,
    youtube_ids: set[str],
    neutral_q: set[str],
    *,
    category: str,
) -> str:
    src = (d.get("additiveSource") or "").strip()
    detail_en = (d.get("additiveDetail") or {}).get("en", "")
    is_drinx = "Drinx ingest heuristika" in src or "Heuristika — nije lab" in detail_en

    if category == "whisky":
        # Only auto-estimated profiles get heuristic tier + 7.8 cap; Drinx rows keep
        # substantive editorial scores (shop ingest label ≠ rum-style price heuristic).
        if d.get("profileEstimated"):
            return "heuristic"
        if d["id"] in youtube_ids:
            return "youtube-curated"
        if "Excel MASTER" in src or d["id"] in neutral_q or is_drinx:
            return "curated"
        return "curated"

    if is_drinx:
        return "heuristic"
    if d["id"] in youtube_ids:
        return "youtube-curated"
    if "Excel MASTER" in src or d["id"] in neutral_q:
        return "curated"
    if any(x in src for x in ("Systembolaget", "Fat Rum Pirate", "Alko lab", "Rum Revelations", "AOC zakon")):
        return "curated"
    if d.get("profileEstimated"):
        return "heuristic"
    return "curated"


def normalize_whiskybase_rating(raw: float) -> float:
    """Whiskybase community scores are 0–100; catalog blend uses 0–10 like RumRatings."""
    r = float(raw)
    if r > 20:
        return round(r / 10.0, 2)
    return round(r, 2)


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


def apply_calibration(
    drinks: list[dict],
    *,
    category: str,
    youtube_ids: set[str],
    neutral_q: set[str],
    community: list[dict],
    aliases: dict[str, str],
    rules: dict,
    today: str,
) -> bool:
    changed = False
    score_fixes = rules.get("scoreFixes") or {}
    url_fixes = rules.get("urlFixes") or {}
    series = set(rules.get("seriesOverview") or [])
    style_anchor = WHISKY_STYLE_ANCHOR if category == "whisky" else BRANDY_STYLE_ANCHOR

    style_priors = style_medians_from_drinks(
        drinks,
        detect_base_tier=lambda d: detect_base_tier(
            d, youtube_ids, neutral_q, category=category
        ),
        editorial_score=editorial_score,
    )
    anchor_median = style_priors.get(style_anchor)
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

        if rid in score_fixes:
            editorial = float(score_fixes[rid])
        elif d.get("qualityScoreEditorial") is not None:
            editorial = float(d["qualityScoreEditorial"])
        else:
            editorial = float(d.get("qualityScore") or 6.0)
        if d.get("qualityScoreEditorial") != editorial:
            d["qualityScoreEditorial"] = editorial
            changed = True

        base_tier = detect_base_tier(d, youtube_ids, neutral_q, category=category)
        style_prior = style_priors.get(d.get("style") or "other", editorial)

        ext_rating = None
        votes = None
        tier = base_tier
        catalog_q = editorial

        if category == "rum" and community:
            hit = community_match(d, community, aliases)
            if hit:
                ext_rating = float(hit["rating"])
                votes = int(hit.get("votes") or 0)
                catalog_q, tier = rum_community_catalog_score(
                    editorial,
                    ext_rating,
                    votes,
                    base_tier,
                    style_prior,
                )
        elif category == "whisky" and community:
            hit = community_match(d, community, aliases)
            if hit:
                ext_rating = normalize_whiskybase_rating(hit["rating"])
                votes = int(hit.get("votes") or 0)
                catalog_q, tier = whisky_community_catalog_score(
                    editorial,
                    ext_rating,
                    votes,
                    base_tier,
                    style_prior,
                )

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
            if category == "whisky":
                meta["sourceNote"] = rules.get("youtubeWhiskyChannelNote") or rules.get(
                    "youtubeChannelNote"
                )
            else:
                meta["sourceNote"] = rules.get("youtubeChannelNote")
        elif d.get("sourceNote") is not None:
            meta["sourceNote"] = None

        if category == "brandy" and catalog_q is not None and anchor_median is not None:
            style_med = style_priors.get(d.get("style") or "other", anchor_median)
            offset = style_med - anchor_median
            calibrated = brandy_catalog_score(
                float(catalog_q),
                editorial,
                offset,
                tier,
                anchor_median=float(anchor_median),
                ext_rating=ext_rating,
            )
        elif category == "rum" and catalog_q is not None:
            calibrated = float(catalog_q)
            if tier == "heuristic" and ext_rating is None:
                calibrated = min(calibrated, RUM_HEURISTIC_CAP)
        elif category == "whisky" and catalog_q is not None and anchor_median is not None:
            style_med = style_priors.get(d.get("style") or "other", anchor_median)
            offset = style_med - anchor_median
            calibrated = whisky_catalog_score(
                float(catalog_q),
                editorial,
                offset,
                tier,
                anchor_median=float(anchor_median),
                ext_rating=ext_rating,
            )
        else:
            calibrated = None

        if calibrated is not None and d.get("catalogQualityScore") != calibrated:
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
    rum_enrich = load_json(RUM_ENRICH)
    whisky_enrich = load_json(WHISKY_ENRICH)
    rum_youtube = set((rum_enrich.get("enrichments") or {}).keys())
    whisky_youtube = set((whisky_enrich.get("enrichments") or {}).keys())
    neutral = load_json(NEUTRAL)
    neutral_q: dict[str, set[str]] = {"rum": set(), "brandy": set(), "whisky": set()}
    for bucket, cat in (("rums", "rum"), ("brandies", "brandy"), ("whiskies", "whisky")):
        for rid, fields in (neutral.get(bucket) or {}).items():
            if isinstance(fields, dict) and "qualityScore" in fields:
                neutral_q[cat].add(rid)

    rr_community: list[dict] = []
    if RAW_RR.is_file():
        rr_community = [c for c in load_json(RAW_RR) if c.get("rating")]
    wb_community: list[dict] = []
    if RAW_WB.is_file():
        wb_community = [c for c in load_json(RAW_WB) if c.get("rating")]

    rr_aliases: dict[str, str] = dict(rules.get("rumratingsAliases") or {})
    wb_aliases: dict[str, str] = dict(rules.get("whiskybaseAliases") or {})

    today = date.today().isoformat()
    changed = False
    for fname, cat in (
        ("rums.json", "rum"),
        ("brandies.json", "brandy"),
        ("whiskies.json", "whisky"),
    ):
        path = DATA / fname
        drinks = load_json(path)
        yt = rum_youtube if cat == "rum" else whisky_youtube if cat == "whisky" else set()
        comm = rr_community if cat == "rum" else wb_community if cat == "whisky" else []
        aliases = rr_aliases if cat == "rum" else wb_aliases if cat == "whisky" else {}
        if apply_calibration(
            drinks,
            category=cat,
            youtube_ids=yt,
            neutral_q=neutral_q[cat],
            community=comm,
            aliases=aliases,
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