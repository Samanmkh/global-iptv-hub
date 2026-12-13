import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from report_progress import summarize
class ProgressTests(unittest.TestCase):
    def test_counts_and_privacy(self):
        h=dict(schedule=dict(selected_new=2,selected_retry=1,unseen=7),history=[dict(successes=1),dict(successes=0)],eligible=10,tested=3,successful=1,results=[dict(success=True,url="private"),dict(success=False,error="timeout"),dict(success=False,error="timeout")])
        c=dict(documents_collected=2,document_errors={},unique_url_hashes=12)
        s=summarize(h,c,dict(published=False,selected=0))
        self.assertEqual(s["unseen_remaining"],5)
        self.assertEqual(s["historical_ever_successful"],1)
        self.assertEqual(s["failures"],{"timeout":2})
        self.assertNotIn("private",str(s))
        self.assertFalse(s["published"])

    def test_priority_counts(self):
        h=dict(schedule=dict(selected_new=1,selected_retry=1,unseen=2,selected_success_recheck=1),history=[],eligible=3,tested=2,successful=1,results=[dict(success=True,priority="P0"),dict(success=False,priority="P1",error="timeout")])
        c=dict(documents_collected=1,document_errors={},unique_url_hashes=3)
        s=summarize(h,c,{})
        self.assertEqual(s["successful_rechecks"],1)
        self.assertEqual(s["by_priority"]["P0"],{"tested":1,"passed":1})
        self.assertEqual(s["by_priority"]["P1"],{"tested":1,"passed":0})

    def test_queue_diagnostics(self):
        inventory={"P0":{"eligible":9,"unseen":8,"due":0,"deferred":1,"selected":5,"host_blocked":3}}
        h=dict(schedule=dict(selected_new=5,selected_retry=0,unseen=8,inventory_by_priority=inventory),history=[],eligible=9,tested=5,successful=0,results=[])
        c=dict(documents_collected=1,document_errors={},unique_url_hashes=9,probe_priorities={"P0":9})
        s=summarize(h,c,{})
        self.assertEqual(s["queue_by_priority"],inventory)
        self.assertEqual(s["source_candidate_priorities"],{"P0":9})

    def test_lg_comparison_keeps_strict_counts(self):
        h = dict(schedule=dict(selected_new=0, selected_retry=2, unseen=0), history=[],
                 eligible=2, tested=2, successful=1,
                 results=[dict(success=False, error="decode_failed", lg_observed_status="played",
                               decode_observation="decoded_av_with_h264_buffering_warning"),
                          dict(success=True, lg_observed_status="no_playback")])
        c = dict(documents_collected=1, document_errors={}, unique_url_hashes=2)
        result = summarize(h, c, {})
        self.assertEqual(result["successful_this_run"], 1)
        self.assertEqual(result["probe_lg_comparison"], {
            "decoded_av_with_h264_buffering_warning": 1,
            "lg_played_at_previous_test": 1,
            "lg_played_but_strict_failed": 1,
            "lg_no_playback_at_previous_test": 1,
        })
