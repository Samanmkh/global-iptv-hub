import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from vod_review_queue import choose, title_year_conflict


class TitleYearTests(unittest.TestCase):
    def test_explicit_years(self):
        self.assertTrue(title_year_conflict("Example (restored) (1953, thriller)", 2021))
        self.assertTrue(title_year_conflict("Example [1964]", 2022))
        self.assertFalse(title_year_conflict("Example (2022)", 2022))
        self.assertFalse(title_year_conflict("2001 nights (1080p)", 2022))

    def test_conflict_does_not_take_a_slot(self):
        def item(title):
            return dict(status="metadata_ok", title=title, year=2021,
                        license_claim="https://creativecommons.org/licenses/by/4.0/",
                        files=[dict(name="example.mp4", size=5000000, length=5000)])
        items = {"ia:old": item("Example (1932, drama)"), "ia:new": item("New (2021)")}
        rows = choose({}, items, {}, datetime(2026, 12, 17, tzinfo=timezone.utc))
        self.assertEqual([r["archive_id"] for r in rows], ["ia:new"])
        self.assertTrue(rows[0]["feature_hint"])
        self.assertFalse(rows[0]["approved"])
        self.assertEqual(len(items), 2)
