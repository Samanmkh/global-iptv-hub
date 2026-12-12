import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from probe_streams import error_diagnostics

class ErrorDetailTests(unittest.TestCase):
    def test_fixed_labels(self):
        result=error_diagnostics("Non-monotonous DTS\nFailed to open segment https://example.invalid/private\nUnrecognized message",0)
        self.assertEqual(result["error_details"],["hls_segment","timestamp_order","unclassified_line"])
        self.assertEqual(result["exit_code"],0)
        self.assertEqual(result["error_lines"],3)
        self.assertNotIn("private",str(result))
    def test_empty(self):
        self.assertEqual(error_diagnostics(" \n",0)["error_details"],[])
    def test_multiple_labels(self):
        self.assertEqual(error_diagnostics("Error muxing a packet: invalid data found",1)["error_details"],["input_invalid","muxer_output"])
