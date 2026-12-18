import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from backup_ranking import choose_hosts

def candidate(id,host,**kwargs):
    return dict(dict(id=id,host_key=host,latest_success=True,state="healthy_candidate",score=80),**kwargs)

class BackupRankingTests(unittest.TestCase):
    def test_stability_and_tv(self):
        rows=[candidate("a","1",score=99),candidate("b","2",stability=True,score=40),
              candidate("c","3",stability=False),candidate("d","4",tv_status="stalled"),
              candidate("e","2",score=100),candidate("f","5",latest_success=False)]
        self.assertEqual(choose_hosts(rows),["b","a"])
    def test_tv_played_preferred_and_unknown_host_excluded(self):
        rows=[candidate("a","1"),candidate("b","2",tv_status="played"),candidate("c","")]
        self.assertEqual(choose_hosts(rows),["b","a"])

    def test_reviewed_selection_requires_distinct_reviewed_origins(self):
        from backup_ranking import reviewed_selection
        rows=[candidate(k,k,status="approved",stability=True,channel_id="Example.tv",feed_id="main",url_hash=k,score=100-i) for i,k in enumerate("abcde")]
        reviews={k:dict(reviewed=True,evidence="synthetic fixture",channel_id="Example.tv",feed_id="main",url_hash=k,origin_id=o) for k,o in zip("abcde",["one","one","two","three","four"])}
        result=reviewed_selection(rows,reviews)
        self.assertEqual(result["main"],"a")
        self.assertEqual(result["backups"],["c","d"])
        self.assertEqual(reviewed_selection(rows,{})["backups"],[])
        reviews["c"]["url_hash"]="changed"
        self.assertEqual(reviewed_selection(rows,reviews)["backups"],["d","e"])

    def test_reviewed_selection_rejects_mixed_feeds_but_allows_test_only(self):
        from backup_ranking import reviewed_selection
        a=candidate("a","1",status="approved",stability=True,channel_id="Example.tv",feed_id="one")
        b=candidate("b","2",status="approved",stability=True,channel_id="Example.tv",feed_id="two")
        self.assertEqual(reviewed_selection([a,b],{})["state"],"mixed_feed_review_required")
        self.assertEqual(reviewed_selection([dict(a,status="test_only")],{})["main"],"a")
        self.assertIsNone(reviewed_selection([dict(a,status="blocked")],{})["main"])
