import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from probe_vod import diagnostics,probe

class VODProbeTests(unittest.TestCase):
    def test_diagnostics(self):
        r=diagnostics(SimpleNamespace(stderr="HTTP error 404\nConnection failed",returncode=1))
        self.assertEqual(r["classes"],["network"])
        self.assertEqual(r["error_lines"],2)
    def test_private_url(self):
        self.assertFalse(probe({"url":"https://storage.googleapis.com/test.mp4?token=secret"})["success"])
    def test_unreviewed_host(self):
        self.assertEqual(probe({"url":"https://example.org/test.mp4"})["reason"],"outside_pilot_hosts")

    def test_specific_diagnostics(self):
        r=diagnostics(SimpleNamespace(stderr="HTTP error 403 Forbidden https://example.org/private",returncode=1))
        self.assertIn("http_403",r["signatures"])
        self.assertNotIn("example.org",str(r))

    def test_encoder_diagnostics(self):
        r=diagnostics(SimpleNamespace(stderr="ff_frame_thread_encoder_init failed",returncode=1))
        self.assertIn("encoder",r["signatures"])

    def test_pilot_test_access_independent_of_publication(self):
        from probe_vod import pilot_test_eligible
        row=dict(title="Example",year=2025,source="synthetic",approved=False,diagnostic_test_authorized=True)
        self.assertTrue(pilot_test_eligible(row))
        self.assertFalse(pilot_test_eligible(dict(row,diagnostic_test_authorized=False,approved=True)))
        self.assertFalse(pilot_test_eligible(dict(row,year=1990)))
