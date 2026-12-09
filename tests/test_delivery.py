import hashlib
import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from delivery import prepare,validate
from playlist_guard import fingerprint
from build_playlist import render

class DeliveryTests(unittest.TestCase):
    def setUp(self):
        self.row=dict(id="fixture",channel_id="Example.us",name="Example",country="US",categories=["news"],url="https://example.org/live.m3u8",status="approved",public_access=True,unencrypted=True,review_evidence="synthetic fixture")
        self.snapshot=dict(entries=[fingerprint(self.row)],m3u=render([self.row]))
    def test_valid_delivery(self):
        with tempfile.TemporaryDirectory() as d:
            result=prepare(self.snapshot,[self.row],d)
            self.assertEqual(result["status"],"ready")
            self.assertFalse(result["published"])
            self.assertEqual((Path(d)/"global.m3u").read_text(),self.snapshot["m3u"])
    def test_revoked(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):
                prepare(self.snapshot,[],d)
            self.assertFalse((Path(d)/"global.m3u").exists())
    def test_unrecognized_stream(self):
        with tempfile.TemporaryDirectory() as d:
            snapshot=dict(self.snapshot,m3u=self.snapshot["m3u"].replace("example.org","unknown.example.org"))
            with self.assertRaises(ValueError):
                prepare(snapshot,[self.row],d)
    def test_empty_and_incomplete(self):
        for m3u in ("#EXTM3U\n","#EXTM3U\n#EXTINF:-1,Example\n","invalid\n"):
            with self.assertRaises(ValueError):
                validate(m3u,set())
