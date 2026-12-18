import sys
import unittest
import sqlite3
import hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from experimental_playlist import build,render

class TestPlaylistTests(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.executescript("CREATE TABLE streams(id TEXT,url_hash TEXT);CREATE TABLE checks(id INTEGER PRIMARY KEY,stream_id TEXT,checked_at TEXT,success INTEGER,result TEXT);")
    def row(self,id="a",url="https://example.org/live.m3u8",success=True,channel=None):
        h=hashlib.sha256(url.encode()).hexdigest()
        self.db.execute("INSERT INTO streams VALUES(?,?)",(id,h))
        self.db.execute("INSERT INTO checks(stream_id,checked_at,success,result) VALUES(?,?,?,?)",(id,"2026-12-09",int(success),"{}"))
        return dict(id=id,url=url,channel_id=channel,priority="P0")
    def test_unknown_success(self):
        r=self.row()
        rows,report=build([r,r],self.db,[],True)
        self.assertEqual(report["included"],1)
        self.assertIn("Test - Unidentified",render(rows))
    def test_requires_success(self):
        self.assertEqual(build([self.row(success=False)],self.db,[],True)[1]["included"],0)
    def test_secret_excluded(self):
        self.assertEqual(build([self.row(url="https://example.org/live.m3u8?token=x")],self.db,[],True)[1]["included"],0)
    def test_changed_url_excluded(self):
        r=self.row()
        r["url"]="https://example.org/changed.m3u8"
        self.assertEqual(build([r],self.db,[],True)[1]["included"],0)
    def test_recheck(self):
        r=self.row(channel="Example.ir")
        self.db.execute("INSERT INTO checks(stream_id,checked_at,success,result) VALUES('a','2026-12-10',0,'{}')")
        rows,report=build([r],self.db,[],True)
        self.assertEqual(report["latest_success"],0)
        self.assertIn("Test - Recheck",render(rows))
    def test_technical_preview_independent(self):
        from experimental_playlist import review
        row=self.row()
        self.assertEqual(review([row],self.db,[])[1]["included"],1)
        with self.assertRaises(ValueError):
            build([row],self.db,[],False)
    def test_no_authorization(self):
        with self.assertRaises(ValueError):
            build([],self.db,[],False)

    def test_withheld_publication_keeps_review_and_withdraws_live_exports(self):
        import json
        import tempfile
        from unittest.mock import patch
        from experimental_playlist import publish_test
        row=self.row()
        self.db.execute("CREATE TABLE stability_checks(id INTEGER, url_hash TEXT, success INTEGER, checked_at TEXT)")
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            for name in ("config","reports","data"):
                (root/name).mkdir()
            (root/"config/test_playlist_policy.json").write_text(json.dumps({"owner_authorized":False}))
            (root/"reports/channel_inventory.json").write_text("[]")
            (root/"data/tv_observations.json").write_text('{"observations":[]}')
            for name in ("global-test.m3u","global-stable-test.m3u"):
                (root/name).write_text("old")
            with patch("experimental_playlist.ROOT",root):
                publish_test([row],self.db)
            result=json.loads((root/"reports/test_playlist_summary.json").read_text())
            self.assertEqual(result["technical_review_count"],1)
            self.assertTrue(result["publication_withheld"])
            self.assertEqual(result["included"],0)
            self.assertEqual((root/"global-test.m3u").read_text(),"#EXTM3U\n")
            self.assertEqual((root/"global-stable-test.m3u").read_text(),"#EXTM3U\n")
