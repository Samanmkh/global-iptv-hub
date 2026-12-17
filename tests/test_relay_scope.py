import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from experimental_playlist import GEM_RELAY_CANDIDATES, manual_tv_rows


class ReviewedRelayTests(unittest.TestCase):
    def test_exact_review_only(self):
        row=dict(name="GEM Onyx",url=GEM_RELAY_CANDIDATES["GEM Onyx"],
                 source="https://example.org/catalog",short_check="decoded",
                 manifest_check="public_media_playlist",check_run=1)
        self.assertEqual(len(manual_tv_rows([row])),1)
        for delta in ({"url":row["url"]+"&token=private"},{"name":"GEM River"},
                      {"check_run":None},{"short_check":"timeout"},{"source":""},
                      {"url":"https://example.org/?url=https://example.org/list.m3u8"}):
            with self.assertRaises(ValueError):
                manual_tv_rows([dict(row,**delta)])
