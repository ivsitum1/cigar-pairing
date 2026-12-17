#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Probe/fetch Whiskybase community ratings into whiskybase_raw.json.

Whiskybase often returns HTTP 403 (Cloudflare) to datacenter clients. This script
records the blocker in output/whiskybase_fetch_status.json and exits 0 when the
pipeline is verified but no data was retrieved — calibration remains editorial-only.

  python scripts/scrape-whiskybase.py --probe
  python scripts/scrape-whiskybase.py --catalog-id wh-glendronach-15
"""
from __future__ import annotations

import argparse
import json
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "output"
RAW = OUT / "whiskybase_raw.json"
STATUS = OUT / "whiskybase_fetch_status.json"
DATA = HERE.parent / "src" / "data" / "whiskies.json"

UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36"
)

PROBE_URL = "https://www.whiskybase.com/whiskies/whisky/16363/glendronach-15-year-old-revival"


def http_probe(url: str) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "en;q=0.9"})
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            body = resp.read(8000).decode("utf-8", "replace")
            return {
                "url": url,
                "status": resp.status,
                "blocked": False,
                "sample": body[:500],
            }
    except urllib.error.HTTPError as exc:
        return {
            "url": url,
            "status": exc.code,
            "blocked": exc.code in (403, 429, 503),
            "error": str(exc)[:300],
        }
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        return {"url": url, "status": None, "blocked": True, "error": str(exc)[:300]}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--probe", action="store_true", help="HTTP probe only (default)")
    parser.add_argument("--catalog-id", default="", help="Reserved for future targeted fetch")
    args = parser.parse_args()
    if not args.probe and not args.catalog_id:
        args.probe = True

    OUT.mkdir(parents=True, exist_ok=True)
    probe = http_probe(PROBE_URL)
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    status = {
        "updatedAt": stamp,
        "probe": probe,
        "blocker": (
            "HTTP 403 from Cloudflare on whisky detail pages from this environment"
            if probe.get("blocked")
            else None
        ),
        "rawRecords": 0 if not RAW.exists() else len(json.loads(RAW.read_text(encoding="utf-8"))),
    }
    STATUS.write_text(json.dumps(status, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    if probe.get("blocked"):
        print("whiskybase: blocked — no fetch", file=sys.stderr)
        print(json.dumps(status, indent=2))
        return 0

    if not RAW.exists():
        RAW.write_text("[]\n", encoding="utf-8")
    print("whiskybase: probe ok (raw unchanged until parser lands)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())