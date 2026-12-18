import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from live_review_registry import load_review_streams
from validate_sources import check

class IndependentLiveRegistryTests(unittest.TestCase):
    def test_technical_registry_does_not_read_publication_registry(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            (root/"config").mkdir()
            technical=dict(id="test",status="test_only",url="https://example.invalid/test.m3u8")
            (root/"config/pilot_streams.json").write_text(json.dumps({"streams":[technical,dict(technical,status="blocked")]}))
            # Invalid JSON would fail if technical stages read publication approvals.
            (root/"config/approved_streams.json").write_text("not readable as JSON")
            self.assertEqual(load_review_streams(root),[technical])
    def test_source_validation_does_not_report_publication_status(self):
        from types import SimpleNamespace
        from unittest.mock import MagicMock
        response=MagicMock()
        response.__enter__.return_value=SimpleNamespace(status=200,read=lambda n:b'[{"id":"test"}]')
        with patch("validate_sources.urllib.request.urlopen",return_value=response):
            result=check(dict(url="https://example.invalid",kind="metadata",rights_status="pending",enabled=True))
        self.assertEqual(result["status"],"valid")
        self.assertNotIn("rights_status",result)

    def test_early_live_and_vod_paths_do_not_read_publication_registries(self):
        scripts=Path(__file__).resolve().parents[1]/"scripts"
        for name in ("collect_channels.py","build_probe_queue.py","probe_streams.py","target_live_diagnostics.py","live_review_registry.py","discover_vod.py","vod_metadata.py","vod_review_queue.py","vod_series_metadata.py","vod_film_metadata.py"):
            with self.subTest(name=name):
                source=(scripts/name).read_text()
                self.assertNotIn("approved_streams.json",source)
                self.assertNotIn("vod_publication_approvals.json",source)
