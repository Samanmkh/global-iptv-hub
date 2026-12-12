import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from probe_streams import error_diagnostics
from web_directory import matches

class DiagnosticTests(unittest.TestCase):
    def test_timestamp_and_privacy(self):
        r=error_diagnostics("Non-monotonous DTS timestamp https://example.org/secret",0)
        self.assertEqual(r["error_classes"],["timestamp"])
        self.assertEqual(r["error_lines"],1)
        self.assertNotIn("secret",str(r))
    def test_clean(self):
        self.assertEqual(error_diagnostics("",0),dict(exit_code=0,error_lines=0,error_classes=[],error_details=[]))
    def test_network(self):
        self.assertIn("network",error_diagnostics("Connection timed out",1)["error_classes"])
    def test_heading_and_image(self):
        self.assertEqual(matches('<h3>GEM TV</h3><img alt="AVA Family HD">',["gem tv","ava family"]),["ava family","gem tv"])
