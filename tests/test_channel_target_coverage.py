import sys
import sqlite3
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from channel_target_coverage import coverage, history_summary

class TargetCoverageTests(unittest.TestCase):
    def test_gem_plus_and_sports_variants(self):
        cfg={"groups":[{"priority":"P0","names":["GEM TV","GEM TV +","GEM Series","GEM Series +","Real Madrid TV English"]}]}
        pl='\n'.join('#EXTINF:-1 group-title="Example",'+n for n in ["GEM TV +","GEM Series Plus","Real Madrid TV English (720p)"])
        self.assertEqual([x["entries"] for x in coverage(cfg,pl)["targets"]],[0,1,0,1,1])

    def test_football_memberships_keep_source(self):
        from experimental_playlist import football_memberships
        row=("Turkey - Sports","Tivibu Spor [abcdef12]","https://example.invalid/live","abcdef12",True)
        result=football_memberships([row])
        self.assertEqual([x[0] for x in result],["Turkey - Sports","Football"])
        self.assertEqual(football_memberships(result),result)
        self.assertEqual(len(football_memberships([("Turkey - Sports","Tivibu Spor 2",*row[2:])])),1)

    def test_alias_and_recheck(self):
        config={"groups":[{"priority":"P0","names":["IRIB TV1","OXIR"]}]}
        playlist='#EXTM3U\n#EXTINF:-1 group-title="Test - Recheck",IRIB 1 [abcdef12]\nhttps://example.invalid/a\n'
        result=coverage(config,playlist)
        self.assertEqual(result["matched_targets"],1)
        self.assertEqual(result["targets"][0]["recheck_entries"],1)
        self.assertEqual(result["targets"][1]["entries"],0)
        self.assertNotIn("example.invalid",str(result))
    def test_no_substring_match(self):
        config={"groups":[{"priority":"P0","names":["4U"]}]}
        playlist='#EXTINF:-1 group-title="Other, group",OnTV4U [abcdef12]\n'
        self.assertEqual(coverage(config,playlist)["matched_targets"],0)

    def test_history_latest_and_missing(self):
        with sqlite3.connect(":memory:") as db:
            db.executescript("""
                CREATE TABLE streams(id TEXT, url_hash TEXT);
                CREATE TABLE checks(id INTEGER, stream_id TEXT, checked_at TEXT, success INTEGER, result TEXT);
                CREATE TABLE stability_checks(id INTEGER, url_hash TEXT, checked_at TEXT, success INTEGER);
                INSERT INTO streams VALUES ('one','a'),('two','a');
                INSERT INTO checks VALUES (1,'one','2026-12-01',1,'{}'),
                    (2,'two','2026-12-02',0,'{"error":"timeout"}');
                INSERT INTO stability_checks VALUES (1,'a','2026-12-01',1),
                    (2,'a','2026-12-02',0);
            """)
            result=history_summary(db,{"a","b"})
            self.assertEqual(result["tested"],1)
            self.assertEqual(result["untested"],1)
            self.assertEqual(result["attempts"],2)
            self.assertEqual(result["successes"],1)
            self.assertEqual(result["latest_failed"],1)
            self.assertEqual(result["failure_reasons"],{"timeout":1})
            self.assertEqual(result["stable_latest_tested"],1)
            self.assertEqual(result["stable_latest_passed"],0)
            self.assertEqual(result["last_checked_at"],"2026-12-02")
            self.assertEqual(set(history_summary(db,set())),set(result))
            self.assertNotIn("stream_id",str(result))

    def test_unknown_error_not_exposed(self):
        with sqlite3.connect(":memory:") as db:
            db.executescript("""
                CREATE TABLE streams(id TEXT, url_hash TEXT);
                CREATE TABLE checks(id INTEGER, stream_id TEXT, checked_at TEXT, success INTEGER, result TEXT);
                CREATE TABLE stability_checks(id INTEGER, url_hash TEXT, checked_at TEXT, success INTEGER);
                INSERT INTO streams VALUES ('one','a');
                INSERT INTO checks VALUES (1,'one','2026-12-01',0,'{"error":"private text"}');
            """)
            result=history_summary(db,{"a"})
            self.assertEqual(result["failure_reasons"],{"unknown":1})
            self.assertNotIn("private text",str(result))

    def test_failure_diagnostics_are_bounded_and_distinguish_missing(self):
        with sqlite3.connect(":memory:") as db:
            db.executescript("""
                CREATE TABLE streams(id TEXT, url_hash TEXT);
                CREATE TABLE checks(id INTEGER, stream_id TEXT, checked_at TEXT, success INTEGER, result TEXT);
                CREATE TABLE stability_checks(id INTEGER, url_hash TEXT, checked_at TEXT, success INTEGER);
                INSERT INTO streams VALUES ('one','a'),('two','b'),('three','c');
                INSERT INTO checks VALUES
                    (1,'one','2026-12-01',0,'{"error":"decode_failed","error_classes":["timestamp","timestamp","codec","private text",{}],"video_frames":200,"audio_frames":300,"exit_code":0,"error_details":["timestamp_order","timestamp_order","private text",{}]}'),
                    (2,'two','2026-12-02',0,'{"error":"metadata_failed","error_classes":["network"],"exit_code":1}'),
                    (3,'three','2026-12-02',0,'invalid json');
            """)
            result=history_summary(db,{"a","b","c"})
            self.assertEqual(result["latest_failure_diagnostics"],{
                "error_classes":{"timestamp":1,"codec":1,"network":1},
                "decoded_av":{"both":1,"unknown":2},
                "exit_status":{"zero":1,"nonzero":1,"unknown":1},
                "class_evidence_missing":1,
                "error_details":{"timestamp_order":1},
                "detail_evidence_missing":2,
                "zero_exit_both_av_with_stderr":0,
                "zero_exit_both_av_stderr_unknown":1})
            self.assertNotIn("private text",str(result))
