import json
import subprocess
import sys
from unittest.mock import patch
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from probe_streams import error_diagnostics, probe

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

    def test_h264_buffering_sps_is_narrow_and_keeps_other_lines(self):
        warning = "[h264 @ 0x123] non-existing SPS 0 referenced in buffering period"
        self.assertEqual(error_diagnostics(warning, 0)["error_details"], ["h264_buffering_sps"])
        self.assertEqual(
            error_diagnostics(warning + "\nError while decoding stream", 0)["error_details"],
            ["decode_damage", "h264_buffering_sps"],
        )

    def test_decoded_warning_remains_separate_from_strict_pass(self):
        metadata = {"streams": [{"codec_type": "video"}, {"codec_type": "audio"}]}
        probe_result = subprocess.CompletedProcess([], 0, json.dumps(metadata), "")
        warning = "[NULL @ 0x123] non-existing SPS 0 referenced in buffering period"
        decode_result = subprocess.CompletedProcess([], 0, "0,0,0,1,1,abcd\n1,0,0,1,1,ef12\n", warning)
        with patch("probe_streams.run", return_value=probe_result), patch(
            "probe_streams.run_framehash", return_value=(decode_result, 25)
        ):
            result = probe("https://example.invalid/live.m3u8")
        self.assertFalse(result["success"])
        self.assertEqual(result["error"], "decode_failed")
        self.assertEqual(result["decode_observation"], "decoded_av_with_h264_buffering_warning")
