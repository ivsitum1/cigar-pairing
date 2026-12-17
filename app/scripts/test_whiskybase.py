# -*- coding: utf-8 -*-
from __future__ import annotations

import json
import unittest
from pathlib import Path

from whiskybase_shared import community_match_for_catalog, whiskybase_id_from_url


class WhiskybaseHelpersTests(unittest.TestCase):
    def test_id_from_url(self) -> None:
        self.assertEqual(
            whiskybase_id_from_url(
                "https://www.whiskybase.com/whiskies/whisky/16363/glendronach-15-year-old-revival"
            ),
            "16363",
        )

    def test_community_match_with_alias(self) -> None:
        drink = {
            "id": "wh-glendronach-15",
            "name": "GlenDronach 15 Revival",
            "brand": "GlenDronach",
            "style": "speyside-sherry",
        }
        community = [
            {
                "sourceId": "16363",
                "name": "GlenDronach 15 Revival",
                "brand": "GlenDronach",
                "rating": 8.85,
                "votes": 1200,
            }
        ]
        aliases = {
            "wh-glendronach-15": "https://www.whiskybase.com/whiskies/whisky/16363/x"
        }
        hit = community_match_for_catalog(drink, community, aliases=aliases)
        self.assertIsNotNone(hit)
        assert hit is not None
        self.assertEqual(hit["sourceId"], "16363")
        self.assertEqual(hit["rating"], 8.85)

    def test_probe_status_file_exists_after_script(self) -> None:
        status = Path(__file__).resolve().parent / "output" / "whiskybase_fetch_status.json"
        if not status.is_file():
            self.skipTest("run scrape-whiskybase.py --probe first")
        data = json.loads(status.read_text(encoding="utf-8"))
        self.assertIn("probe", data)


if __name__ == "__main__":
    unittest.main()