import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from media_recency import eligible_media_ids,summarize

class MediaRecencyTests(unittest.TestCase):
    def test_protected_channels(self):
        def row(cid,**kw):
            return dict(dict(channel_id=cid,country="US",languages=["eng"],categories=["movies"]),**kw)
        inventory=[row("english"),row("iran",country="IR"),row("persian",languages=["fas"]),
                   row("p0",priority="P0"),row("unknown",languages=[]),row("mixed",languages=["eng","pes"]),
                   row("news",categories=["news"])]
        self.assertEqual(eligible_media_ids(inventory),{"english"})
        self.assertEqual(eligible_media_ids(inventory+[row("english",languages=["fas"])]),set())

    def test_recent_and_duplicate_slots(self):
        rows=[("movie","main",str(i),2026) for i in range(5)]
        result=summarize(rows+rows,2026)[0]
        self.assertEqual(result["programmes"],5)
        self.assertEqual(result["status"],"recent_schedule_candidate")
        self.assertFalse(result["playback_verified"])
        result=summarize(rows+[("movie","main","0",1990)],2026)[0]
        self.assertEqual(result["dated"],4)
        self.assertEqual(result["status"],"insufficient_or_mixed_evidence")
