import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from publish_playlist import sync
from playlist_guard import fingerprint
from build_playlist import render

class PublishTests(unittest.TestCase):
    def test_transition_and_revocation(self):
        row=dict(id="fixture",channel_id="Example.us",name="Example",country="US",categories=["news"],url="https://example.org/live.m3u8",status="approved",public_access=True,unencrypted=True,review_evidence="synthetic fixture")
        snapshot=dict(entries=[fingerprint(row)],m3u=render([row]))
        fallback="#EXTM3U\n#EXTINF:-1,TEST\nhttps://example.org/test.m3u8\n"
        with tempfile.TemporaryDirectory() as d:
            target=Path(d)/"global.m3u"
            self.assertEqual(sync(None,[],target,fallback),"restore_test_pilot")
            self.assertEqual(sync(None,[],target,fallback),"retain_test_pilot")
            self.assertEqual(sync(snapshot,[row],target,fallback),"updated")
            self.assertEqual(target.read_text(),snapshot["m3u"])
            self.assertEqual(sync(snapshot,[row],target,fallback),"unchanged")
            self.assertEqual(sync(snapshot,[],target,fallback),"restore_test_pilot_invalid_snapshot")
            self.assertEqual(target.read_text(),fallback)
    def test_no_snapshot_after_withdrawal(self):
        with tempfile.TemporaryDirectory() as d:
            target=Path(d)/"global.m3u"
            target.write_text("old playlist")
            self.assertEqual(sync(None,[],target,"test"),"restore_test_pilot")
            self.assertEqual(target.read_text(),"test")
