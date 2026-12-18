import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from target_live_diagnostics import select, diagnose

class TargetLiveTests(unittest.TestCase):
    def row(self):
        return dict(id="fixture",url="https://example.invalid/live",status="approved",
                    public_access=True,unencrypted=True,review_evidence="fixture",
                    diagnostic_test_authorized=True)
    def test_reviewed_public_candidate_gate(self):
        r=self.row()
        self.assertEqual(select([r],["fixture"]),[r])
        self.assertEqual(select([r],[]),[])
        self.assertEqual(select([dict(r,diagnostic_test_authorized=False)],["fixture"]),[])
        self.assertEqual(select([dict(r,status="test_only")],["fixture"]),[dict(r,status="test_only")])
        self.assertEqual(select([dict(r,status="test_only",public_access=False)],["fixture"]),[])
    def test_no_duplicate_opt_in(self):
        r=self.row()
        r.pop("diagnostic_test_authorized")
        r["status"]="test_only"
        self.assertEqual(select([r],["fixture"]),[r])
        for invalid in (dict(r,diagnostic_test_authorized=False),dict(r,diagnostic_test_authorized=None),dict(r,public_access=False),dict(r,unencrypted=False),dict(r,review_evidence=""),dict(r,url="https://example.invalid/live?token=fixture")):
            self.assertEqual(select([invalid],["fixture"]),[])
    def test_failed_short_with_av(self):
        r=self.row()
        result=diagnose(r,lambda url:dict(success=False,video=True,audio=True,exit_code=0,error_details=["unclassified_line"]),
                        lambda url,duration,paced:dict(success=True,duration=duration))
        self.assertFalse(result["short"]["success"])
        self.assertEqual(result["sustained"]["duration"],300)
        self.assertFalse(result["device_verified"])
        self.assertNotIn(r["url"],str(result))
    def test_no_av(self):
        result=diagnose(self.row(),lambda url:dict(success=False,video=False,audio=True,exit_code=0),
                        lambda *args:self.fail("unexpected sustained test"))
        self.assertIsNone(result["sustained"])
