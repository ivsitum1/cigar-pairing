# -*- coding: utf-8 -*-
"""Bridge to TS drink URL verification (single source of truth in drinkBuyLink.ts)."""
from __future__ import annotations

import json
import subprocess
from functools import lru_cache
from pathlib import Path

APP = Path(__file__).resolve().parent.parent
CLI = APP / "scripts" / "drink_url_match_cli.ts"

_BATCH_CACHE: dict[tuple[str, str], tuple[bool, bool]] = {}


class DrinkUrlVerifyError(RuntimeError):
    """TS drink URL verifier failed — do not treat URLs as mismatched."""


def _run_batch(pairs: list[tuple[str, str]]) -> None:
    missing = list(dict.fromkeys((n, u) for n, u in pairs if (n, u) not in _BATCH_CACHE))
    if not missing:
        return
    payload = "\n".join(
        json.dumps({"name": n, "url": u}, ensure_ascii=False) for n, u in missing
    )
    proc = subprocess.run(
        ["npx", "tsx", str(CLI), "--batch"],
        cwd=str(APP),
        input=payload,
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )
    if proc.returncode != 0:
        err = (proc.stderr or proc.stdout or "tsx failed").strip()[:500]
        raise DrinkUrlVerifyError(err)
    try:
        rows = json.loads(proc.stdout.strip() or "[]")
    except json.JSONDecodeError as exc:
        raise DrinkUrlVerifyError(f"invalid JSON from tsx: {exc}") from exc
    if not isinstance(rows, list) or len(rows) != len(missing):
        raise DrinkUrlVerifyError(
            f"unexpected batch size: got {len(rows) if isinstance(rows, list) else type(rows).__name__} "
            f"for {len(missing)} pairs"
        )
    for (n, u), row in zip(missing, rows):
        _BATCH_CACHE[(n, u)] = (bool(row.get("product")), bool(row.get("verified")))


@lru_cache(maxsize=8192)
def _check(name: str, url: str) -> tuple[bool, bool]:
    if not url:
        return False, False
    if (name, url) in _BATCH_CACHE:
        return _BATCH_CACHE[(name, url)]
    _run_batch([(name, url)])
    if (name, url) not in _BATCH_CACHE:
        raise DrinkUrlVerifyError("missing batch result")
    return _BATCH_CACHE[(name, url)]


def warm_cache(pairs: list[tuple[str, str]], *, chunk: int = 200) -> None:
    """Pre-verify many (name, url) pairs in one TS process (for catalog scans)."""
    todo = list(dict.fromkeys((n, u) for n, u in pairs if u and (n, u) not in _BATCH_CACHE))
    for i in range(0, len(todo), chunk):
        _run_batch(todo[i : i + chunk])


def is_drink_product_url(url: str | None) -> bool:
    if not url:
        return False
    product, _ = _check("-", url)
    return product


def url_matches_drink_name(name: str, url: str | None) -> bool:
    if not url:
        return False
    _, verified = _check(name, url)
    return verified


def verified_product_url(name: str, url: str | None) -> str | None:
    if not url:
        return None
    return url if url_matches_drink_name(name, url) else None