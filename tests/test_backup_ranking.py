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
