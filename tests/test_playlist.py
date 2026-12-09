import sys
import unittest
import hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from build_playlist import choose, render
from build_probe_queue import build_queue

def row(id="a",status="approved"):
    return dict(id=id,channel_id="Example.us",name="Example",url="https://example.org/"+id+".m3u8",status=status,public_access=True,unencrypted=True,review_evidence="fixture only",country="US",languages=["eng"],categories=["news"])
def score(r,n=90,state="healthy_candidate"):
    return dict(score=n,state=state,latest_success=True,url_hash=hashlib.sha256(r["url"].encode()).hexdigest())
class PlaylistTests(unittest.TestCase):
    def test_best(self):
        a,b=row(),row("b")
        self.assertEqual(choose([a,b],{"a":score(a),"b":score(b,80)}),[a])
    def test_test_only_excluded(self):
        a=row(status="test_only")
        self.assertEqual(choose([a],{"a":score(a)}),[])
    def test_provisional_excluded(self):
        a=row()
        self.assertEqual(choose([a],{"a":score(a,state="provisional")}),[])
    def test_hash_change(self):
        a=row()
        self.assertEqual(choose([a],{"a":dict(score(a),url_hash="wrong")}),[])
    def test_group_output(self):
        a=row()
        s=render([a])
        self.assertTrue(s.startswith("#EXTM3U\n"))
        self.assertEqual(s.count(a["url"]),2)
    def test_queue(self):
        a=row()
        h=score(a)["url_hash"]
        q=build_queue([dict(a,streams={h:[]})],[a,a])
        self.assertEqual(len(q),1)
        self.assertTrue(q[0]["matched"])
        self.assertNotIn("url",q[0])
if __name__=="__main__":
    unittest.main()
