import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from sports_coverage import persian_discovery_gaps

class PersianDiscoveryGapsTests(unittest.TestCase):
    def test_distinct_states(self):
        rows=[]
        for name,h in [("Screened out","a"),("Untested","b"),("Failed","c"),("Short","d"),("Stable","e")]:
            rows.append(dict(name=name,channel_id=name+".ir",languages=["fas"],streams={h:["source"]}))
        rows.append(dict(name="Unresolved",channel_id=None,languages=[],streams={"f":["source"]}))
        report=persian_discovery_gaps(rows,{"labels":["Missing","Unresolved","Screened out","Untested","Failed","Short","Stable"]},set("bcde"),set("cde"),set("de"),set("e"))
        self.assertEqual([r["state"] for r in report["rows"]],["not_catalogued","identity_review","no_eligible_candidate","untested_candidate","latest_checks_failed","short_success","stable_observed"])
    def test_plus_and_ambiguity(self):
        rows=[dict(name="GEM Drama Plus",channel_id=i,languages=["fas"],streams={"x":["source"]}) for i in ("a","b")]
        rows.append(dict(name="GEM Drama",channel_id="foreign",languages=["eng"],streams={"y":["source"]}))
        report=persian_discovery_gaps(rows,{"labels":["GEM Drama","GEM Drama+"]},{"x","y"},{"x"},{"x"},set())
        self.assertEqual([r["state"] for r in report["rows"]],["identity_review","ambiguous_identity"])
        self.assertEqual(report["rows"][1]["candidate_hashes"],1)

    def test_documented_reference_aliases(self):
        rows=[dict(name="IRIB 1",channel_id="IRIB1.ir",languages=["fas"],streams={"a":["source"]}),
              dict(name="IRIB 2",channel_id="IRIB2.ir",languages=["fas"],streams={"b":["source"]}),
              dict(name="Other",channel_id="unrelated.ir",languages=["fas"],streams={"c":["source"]})]
        report=persian_discovery_gaps(rows,{"labels":["IRIB TV1","IRIB TV 2","IRIB TV 5"]},set("abc"),set("abc"),set("a"),set("a"))
        self.assertEqual([r["state"] for r in report["rows"]],["stable_observed","latest_checks_failed","not_catalogued"])
        self.assertEqual(report["rows"][0]["identities"],["IRIB1.ir"])

    def test_alias_conflicting_identity_remains_ambiguous(self):
        rows=[dict(name="IRIB 1",channel_id="IRIB1.ir",languages=["fas"],streams={"a":["source"]}),
              dict(name="IRIB TV1",channel_id="other.ir",languages=["fas"],streams={"b":["source"]})]
        report=persian_discovery_gaps(rows,{"labels":["IRIB TV1"]},set("ab"),set("ab"),set("ab"),set())
        self.assertEqual(report["rows"][0]["state"],"ambiguous_identity")
