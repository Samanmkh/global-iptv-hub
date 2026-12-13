import sqlite3
import json
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from channel_target_coverage import history_summary, coverage

class TargetDecodeEvidenceTests(unittest.TestCase):
    def test_counts_strict_rejections_separately(self):
        with sqlite3.connect(":memory:") as db:
            db.executescript("CREATE TABLE streams(id TEXT,url_hash TEXT); CREATE TABLE checks(id INTEGER,stream_id TEXT,checked_at TEXT,success INTEGER,result TEXT); CREATE TABLE stability_checks(id INTEGER,url_hash TEXT,checked_at TEXT,success INTEGER);")
            for i, extra in enumerate([{"error_lines":2},{"error_lines":0},{"error_lines":3,"exit_code":1},{}]):
                sid=str(i)
                db.execute("INSERT INTO streams VALUES(?,?)",(sid,sid))
                row=dict(error="decode_failed",video_frames=12,audio_frames=18,exit_code=0)
                row.update(extra)
                db.execute("INSERT INTO checks VALUES(?,?,?,?,?)",(i,sid,"2026-12-13",0,json.dumps(row)))
            result=history_summary(db,{"0","1","2","3"})
        d=result["latest_failure_diagnostics"]
        self.assertEqual(d["zero_exit_both_av_with_stderr"],1)
        self.assertEqual(d["zero_exit_both_av_stderr_unknown"],2)
        self.assertEqual(result["latest_passed"],0)

    def test_4u_plus_exact_alias(self):
        cfg={"groups":[{"priority":"P0","names":["4U"]}]}
        report=coverage(cfg,'#EXTINF:-1,4U Plus TV\n#EXTINF:-1,Other 4U Plus TV\n')
        self.assertEqual(report["targets"][0]["entries"],1)

    def test_cine_family_keeps_film_and_series_distinct(self):
        cfg={"groups":[{"priority":"P0","names":["Cine Film","Cine Series"]}]}
        report=coverage(cfg,'#EXTINF:-1,Cine Film HD\n#EXTINF:-1,CineSeries HD\n#EXTINF:-1,Other Cine Film HD\n')
        self.assertEqual([t["entries"] for t in report["targets"]],[1,1])
