# -*- coding: utf-8 -*-
"""Whiskybase matching helpers (same contract as rumratings_shared for calibration).

Live fetches are implemented in scrape-whiskybase.py. Calibration only reads
scripts/output/whiskybase_raw.json when present — never fabricates ratings.
"""
from __future__ import annotations

import re
from urllib.parse import urlparse

from rumratings_shared import (  # noqa: WPS433
    best_match,
    community_match_for_catalog,
    lookup_community_by_source_id,
    match_score,
    source_id_from_alias,
)

__all__ = [
    "best_match",
    "community_match_for_catalog",
    "lookup_community_by_source_id",
    "match_score",
    "source_id_from_alias",
    "whiskybase_id_from_url",
]


WHISKYBASE_DETAIL_RE = re.compile(r"/whiskies/whisky/(\d+)", re.I)


def whiskybase_id_from_url(url: str) -> str | None:
    m = WHISKYBASE_DETAIL_RE.search(urlparse(url or "").path)
    return m.group(1) if m else None