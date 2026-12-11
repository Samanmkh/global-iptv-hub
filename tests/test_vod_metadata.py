import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from vod_metadata import extract,refresh

class VODMetadataTests(unittest.TestCase):
    def test_video_filter(self):
        p={"metadata":{"title":"Example"},"files":[{"name":"film.mp4","height":1080},{"name":"poster.jpg"},{"name":"private.mkv","private":"true"}]}
        r=extract(p)
        self.assertEqual(r["file_count"],1)
        self.assertFalse(r["approved"])
        self.assertEqual(r["files"][0]["height"],1080)
    def test_limit_and_history(self):
        candidates={f"ia:film{i}":{"year":2025} for i in range(30)}
        result=refresh(candidates,{},lambda key:{"files":[]},limit=5)
        self.assertEqual(result["last_report"]["attempted"],5)
        result=refresh(candidates,result,lambda key:{"files":[]},limit=5)
        self.assertEqual(result["last_report"]["total"],10)
    def test_error(self):
        def fetch(key):
            raise OSError("fixture")
        result=refresh({"ia:film":{"year":2025}},{},fetch)
        self.assertEqual(result["last_report"]["successful"],0)
        self.assertEqual(result["items"]["ia:film"]["status"],"metadata_error")

    def test_prioritize_license_hint_and_general_slot(self):
        candidates={f"ia:a{i}":{"year":2025} for i in range(8)}
        candidates.update({f"ia:z{i}":{"year":2025,"source_license":"https://creativecommons.org/licenses/by/4.0/"} for i in range(8)})
        result=refresh(candidates,{},lambda key:{"files":[]},limit=4)
        self.assertEqual(sum(k.startswith("ia:z") for k in result["items"]),3)
        self.assertEqual(sum(k.startswith("ia:a") for k in result["items"]),1)

    def test_newest_first(self):
        candidates={"ia:old":{"year":1999},"ia:earlier":{"year":2000},"ia:new":{"year":2026},"ia:unknown":{}}
        result=refresh(candidates,{},lambda key:{"files":[]},limit=1)
        self.assertEqual(list(result["items"]),["ia:new"])
