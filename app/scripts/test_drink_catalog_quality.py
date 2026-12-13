#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""CI gate: catalog quality calibration idempotent; no conflicting canonical SKUs."""
from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path

APP = Path(__file__).resolve().parent.parent
DATA = APP / "src" / "data"
CAL = APP / "scripts" / "calibrate-drink-catalog-quality.py"


class CatalogQualityTests(unittest.TestCase):
    def test_calibration_check_idempotent(self) -> None:
        proc = subprocess.run(
            [sys.executable, str(CAL), "--check"],
            cwd=APP,
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr or proc.stdout)

    def test_hennessy_xxo_above_xo(self) -> None:
        brandies = json.loads((DATA / "brandies.json").read_text(encoding="utf-8"))
        by = {d["id"]: d for d in brandies}
        xo = by["br-hennessy-xo"]["qualityScore"]
        xxo = by["br-hennessy-xxo"]["qualityScore"]
        self.assertGreater(xxo, xo)

    def test_ecs_series_hidden_flag(self) -> None:
        rums = json.loads((DATA / "rums.json").read_text(encoding="utf-8"))
        ecs = next(d for d in rums if d["id"] == "rum-foursquare-ecs-detente-2005")
        self.assertTrue(ecs.get("seriesOverview"))


if __name__ == "__main__":
    unittest.main()