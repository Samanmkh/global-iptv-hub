import sys
import unittest
import tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from playlist_guard import decide,save_snapshot,fingerprint

def row(i):
    return dict(id=str(i),channel_id=f"Example{i}.us",url=f"https://example.org/{i}.m3u8")
class GuardTests(unittest.TestCase):
    def setUp(self):
        self.rows=[row(i) for i in range(10)]
        self.previous=dict(entries=[fingerprint(r) for r in self.rows])
    def test_empty_preserves(self):
        self.assertEqual(decide([],self.rows,self.previous),"retain_stale")
    def test_mass_drop(self):
        self.assertEqual(decide(self.rows[:7],self.rows,self.previous),"retain_stale")
        self.assertEqual(decide(self.rows[:8],self.rows,self.previous),"replace")
    def test_source_error(self):
        self.assertEqual(decide(self.rows,self.rows,self.previous,1),"retain_stale")
        self.assertEqual(decide(self.rows,self.rows,{},1),"no_snapshot")
    def test_revocation_overrides_retention(self):
        self.assertEqual(decide([],self.rows[1:],self.previous),"withdraw")
        self.assertEqual(decide(self.rows[1:2],self.rows[1:],self.previous,1),"replace_after_revocation")
    def test_snapshot_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"snapshot.json"
            render=lambda rows:"#EXTM3U\n"+"\n".join(r["url"] for r in rows)
            self.assertEqual(save_snapshot(p,self.rows,self.rows,render)["action"],"replace")
            before=p.read_bytes()
            self.assertTrue(save_snapshot(p,[],self.rows,render)["stale"])
            self.assertEqual(p.read_bytes(),before)
            self.assertEqual(save_snapshot(p,[],[],render)["action"],"withdraw")
            self.assertFalse(p.exists())
