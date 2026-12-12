import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from target_diagnostic_plan import plan

class TargetDiagnosticPlanTests(unittest.TestCase):
    def test_historical_only(self):
        result=plan({"targets":[{"target":"OXIR","eligible_stream_count":1,
            "eligible_history":{"latest_failed":1,"latest_failure_diagnostics":{"decoded_av":{"both":1},"exit_status":{"zero":1}}}},{"target":"Other"}]})
        self.assertEqual(len(result["targets"]),1)
        self.assertEqual(result["targets"][0]["decoded_both"],1)
        self.assertIsNone(result["targets"][0]["detail_evidence_missing"])
        self.assertEqual(result["network_probes"],0)
        self.assertFalse(result["publication_changed"])
