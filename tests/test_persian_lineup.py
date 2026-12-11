import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from sports_coverage import persian_lineup_coverage

class PersianLineupTests(unittest.TestCase):
    def test_plus_and_language(self):
        rows=[dict(channel_id="a",name="GEM TV",languages=["fas"],streams={"x":[]}),
              dict(channel_id="b",name="GEM TV Plus HD",languages=["fas"],streams={"y":[]}),
              dict(channel_id="c",name="GEM TV Plus",languages=["eng"],streams={"z":[]})]
        out=persian_lineup_coverage(rows,{"labels":["GEM TV+","GEM TV"]},{"y"},{"y"})
        self.assertEqual(out[0]["identity_count"],1)
        self.assertEqual(out[0]["latest_short_and_stable_success"],1)
        self.assertEqual(out[1]["latest_short_success"],0)
    def test_missing_and_ambiguous(self):
        rows=[dict(channel_id=c,name="Persiana Sports",languages=["fas"],streams={"x":[]}) for c in ("a","b")]
        out=persian_lineup_coverage(rows,{"labels":["Persiana Sports","Persiana Sports 2"]},{"x"},set())
        self.assertEqual(out[0]["status"],"ambiguous")
        self.assertEqual(out[0]["candidates"],1)
        self.assertEqual(out[1]["status"],"missing")
