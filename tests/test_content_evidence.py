import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from content_evidence import sample_hashes,proposals

class ContentEvidenceTests(unittest.TestCase):
    def test_bound(self):
        rows=[["0","0","0","1","2",f"{i:064x}"] for i in range(200)]
        self.assertLessEqual(len(sample_hashes(rows)["video"]),64)
    def test_invalid(self):
        self.assertEqual(sample_hashes([["0","0","0","1","2","secret"]]),{"video":[],"audio":[]})
    def test_match(self):
        evidence={k:[f"{i:064x}" for i in range(8)] for k in ("video","audio")}
        rows=[dict(id=x,checked_at="2026-12-09T12:00:00+00:00",evidence=evidence) for x in ("a","b")]
        self.assertEqual(proposals(rows)[0]["status"],"review_only")
        rows[1]["checked_at"]="2026-12-09T12:05:00+00:00"
        self.assertEqual(proposals(rows),[])
    def test_requires_audio(self):
        evidence={"video":[f"{i:064x}" for i in range(8)],"audio":[]}
        rows=[dict(id=x,checked_at="2026-12-09T12:00:00+00:00",evidence=evidence) for x in ("a","b")]
        self.assertEqual(proposals(rows),[])
