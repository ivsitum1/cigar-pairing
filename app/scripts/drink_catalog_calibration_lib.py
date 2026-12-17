# -*- coding: utf-8 -*-
"""Shared catalog quality calibration (rum, brandy, whisky).

Rules are also summarised in scripts/data/drink_catalog_quality_rules.json → calibration.
"""
from __future__ import annotations

import statistics

BRANDY_STYLE_ANCHOR = "cognac-xo"
BRANDY_CATALOG_CEILING = 9.35
BRANDY_CURATED_MAX_ABOVE_EDITORIAL = 0.2
BRANDY_HEURISTIC_CAP = 7.8
BRANDY_LOW_EDITORIAL_BOOST_CAP = 0.12

WHISKY_STYLE_ANCHOR = "speyside-sherry"
WHISKY_CATALOG_CEILING = 9.25
WHISKY_CURATED_MAX_ABOVE_EDITORIAL = 0.25
WHISKY_HEURISTIC_CAP = 7.8
WHISKY_LOW_EDITORIAL_BOOST_CAP = 0.12  # world / low editorial styles

COMMUNITY_M = 20
COMMUNITY_M_CURATED = 28
COMMUNITY_FLOOR_BELOW_CURATED = 1.15
YOUTUBE_M = 15


def bayesian(n: float, ext: float, prior: float, m: float) -> float:
    return round((n * ext + m * prior) / (n + m), 2)


def damp_brandy_style_offset(offset: float, editorial: float, tier: str) -> float:
    """Shrink cross-style shift as editorial approaches the top of the scale."""
    headroom = max(0.0, 9.45 - float(editorial))
    damp = min(1.0, headroom / 2.5)
    if tier in ("curated", "blended", "youtube-curated"):
        damp *= 0.35
    damped = offset * damp
    if offset < 0 and float(editorial) < 6.75:
        # Cheap styles (vinjak, cognac-vs) must not lift bare heuristics past peers.
        damped = max(damped, -BRANDY_LOW_EDITORIAL_BOOST_CAP)
    return damped


def brandy_catalog_score(
    cat_q: float,
    editorial: float,
    style_offset: float,
    tier: str,
    *,
    anchor_median: float,
    ext_rating: float | None,
) -> float:
    """Cross-style comparability without inflating curated armagnac past cognac XO peers."""
    damped = damp_brandy_style_offset(style_offset, editorial, tier)
    calibrated = float(cat_q) - damped
    if tier in ("curated", "blended", "youtube-curated"):
        calibrated = min(calibrated, float(editorial) + BRANDY_CURATED_MAX_ABOVE_EDITORIAL)
    calibrated = min(calibrated, BRANDY_CATALOG_CEILING)
    if tier == "heuristic" and ext_rating is None:
        calibrated = min(calibrated, BRANDY_HEURISTIC_CAP)
    return round(calibrated, 2)


def rum_community_catalog_score(
    editorial: float,
    ext_rating: float,
    votes: int,
    base_tier: str,
    style_prior: float,
) -> tuple[float, str]:
    """Bayesian community blend; curated editorials resist large RR pull-down."""
    if base_tier == "youtube-curated":
        # YouTube note is provenance; catalog number still tracks frozen editorial vs RR.
        blended = bayesian(votes, ext_rating, editorial, COMMUNITY_M_CURATED)
        floor = float(editorial) - COMMUNITY_FLOOR_BELOW_CURATED
        blended = max(blended, floor)
        return blended, "blended"
    if base_tier == "curated":
        blended = bayesian(votes, ext_rating, editorial, COMMUNITY_M_CURATED)
        floor = float(editorial) - COMMUNITY_FLOOR_BELOW_CURATED
        blended = max(blended, floor)
        return blended, "blended"
    if base_tier == "heuristic":
        blended = bayesian(votes, ext_rating, style_prior, COMMUNITY_M)
        return blended, "community"
    blended = bayesian(votes, ext_rating, editorial, COMMUNITY_M)
    return blended, "blended"


def damp_whisky_style_offset(offset: float, editorial: float, tier: str) -> float:
    """Damped cross-style shift; limit upward boost for low editorial / world styles."""
    damped = damp_brandy_style_offset(offset, editorial, tier)
    if offset < 0 and float(editorial) < 6.75:
        # Style below anchor would inflate cheap world blends — cap lift.
        damped = max(damped, -WHISKY_LOW_EDITORIAL_BOOST_CAP)
    return damped


def whisky_catalog_score(
    cat_q: float,
    editorial: float,
    style_offset: float,
    tier: str,
    *,
    anchor_median: float,
    ext_rating: float | None,
) -> float:
    damped = damp_whisky_style_offset(style_offset, editorial, tier)
    calibrated = float(cat_q) - damped
    if tier in ("curated", "blended", "youtube-curated"):
        calibrated = min(calibrated, float(editorial) + WHISKY_CURATED_MAX_ABOVE_EDITORIAL)
    calibrated = min(calibrated, WHISKY_CATALOG_CEILING)
    if tier == "heuristic" and ext_rating is None:
        calibrated = min(calibrated, WHISKY_HEURISTIC_CAP)
    return round(calibrated, 2)


# Whisky community blend uses the same curated/youtube floors as rum.
whisky_community_catalog_score = rum_community_catalog_score


def style_medians_from_drinks(
    drinks: list[dict],
    *,
    detect_base_tier,
    editorial_score,
) -> dict[str, float]:
    buckets: dict[str, list[float]] = {}
    for d in drinks:
        tier = detect_base_tier(d)
        if tier == "heuristic":
            continue
        q = editorial_score(d)
        if q is None:
            continue
        buckets.setdefault(d.get("style") or "other", []).append(q)
    return {s: statistics.median(v) for s, v in buckets.items() if v}