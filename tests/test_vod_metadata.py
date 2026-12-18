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

    def test_license_metadata_does_not_change_selection(self):
        candidates={f"ia:a{i}":{"year":2025} for i in range(8)}
        candidates.update({f"ia:z{i}":{"year":2025,"source_license":"https://creativecommons.org/licenses/by/4.0/"} for i in range(8)})
        result=refresh(candidates,{},lambda key:{"files":[]},limit=4)
        without={k:{**v,"source_license":None} for k,v in candidates.items()}
        other=refresh(without,{},lambda key:{"files":[]},limit=4)
        self.assertEqual(list(result["items"]),list(other["items"]))

    def test_newest_first(self):
        candidates={"ia:old":{"year":1999},"ia:earlier":{"year":2020},"ia:new":{"year":2026},"ia:unknown":{}}
        result=refresh(candidates,{},lambda key:{"files":[]},limit=1)
        self.assertEqual(list(result["items"]),["ia:new"])

    def test_original_date_must_agree_with_index(self):
        for value in ("2021","2021-03","2021-03-11"):
            r=extract({"metadata":{"date":value}},2021)
            self.assertEqual((r["year"],r["year_basis"]),(2021,"date_and_index"))
            self.assertFalse(r["approved"])
        for row in [{"date":"2020"},{"date":"2021-02-30"},{"addeddate":"2021-01-01"},
                    {"date":"2021","year":2020},{"date":["2021"]},{"publicdate":"2021"}]:
            self.assertIsNone(extract({"metadata":row},2021)["year"])
        self.assertIsNone(extract({"metadata":{"date":"1999"}},1999)["year"])

    def test_newer_year_precedes_older_license_hint(self):
        candidates={f"ia:a{i}":{"year":2026} for i in range(8)}
        candidates["ia:open"]={"year":2023,"source_license":"https://creativecommons.org/licenses/by/4.0/"}
        out=refresh(candidates,{},lambda key:{"metadata":{"date":"2023-06-03"}},limit=4)
        self.assertNotIn("ia:open",out["items"])
        self.assertEqual(out["last_report"]["attempted"],4)

    def test_metadata_does_not_store_license_claim(self):
        result=extract({"metadata":{"title":"Example","licenseurl":"fixture"},"files":[]})
        self.assertNotIn("license_claim",result)
