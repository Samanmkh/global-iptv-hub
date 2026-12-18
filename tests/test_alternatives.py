import hashlib
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from build_playlist import alternatives,choose,selection_report

def row(i,feed="",url=None,status="approved"):
    return dict(id=i,channel_id="Example.us",feed_id=feed,name="Example",url=url or f"https://example.org/{i}.m3u8",status=status,public_access=True,unencrypted=True,review_evidence="synthetic")
def ranking(r,score,healthy=True):
    return dict(score=score,state="healthy_candidate" if healthy else "retry_required",latest_success=healthy,url_hash=hashlib.sha256(r["url"].encode()).hexdigest())
class AlternativeTests(unittest.TestCase):
    def test_rank_and_failover(self):
        a,b,c=[row(i) for i in "abc"]
        rs={r["id"]:ranking(r,s) for r,s in zip((a,b,c),(90,80,70))}
        self.assertEqual(choose([a,b,c],rs),[a])
        self.assertEqual(alternatives([a,b,c],rs)[("Example.us","")],[a,b,c])
        rs["a"]=ranking(a,90,False)
        self.assertEqual(choose([a,b,c],rs),[b])
    def test_feed_isolation(self):
        a,b=row("a","east"),row("b","west")
        self.assertEqual(len(choose([a,b],{"a":ranking(a,90),"b":ranking(b,80)})),2)
    def test_approval_and_hash(self):
        a,b=row("a",status="test_only"),row("b")
        rs={"a":ranking(a,99),"b":dict(ranking(b,90),url_hash="wrong")}
        self.assertEqual(choose([a,b],rs),[])
    def test_technical_preview_without_publication(self):
        from build_playlist import technical_alternatives
        a=row("a",status="test_only")
        rs={"a":ranking(a,99)}
        self.assertEqual(technical_alternatives([a],rs)[("Example.us","")],[a])
        self.assertEqual(choose([a],rs),[])
    def test_duplicate_url_and_report(self):
        a=row("a")
        b=row("b",url=a["url"])
        c=row("c")
        rs={"a":ranking(a,90),"b":ranking(b,80),"c":ranking(c,70)}
        pools=alternatives([a,b,c],rs)
        self.assertEqual(pools[("Example.us","")],[a,c])
        self.assertNotIn("https://",str(selection_report(pools,rs)))
