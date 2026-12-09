import sys
import unittest
import sqlite3
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from discovery_queue import candidate, select
from catalog import ingest

class DiscoveryTests(unittest.TestCase):
    def setUp(self):
        self.rule=dict(host="example.org",path_prefix="/public/",channel_id="Example.us",technical_probe_allowed=True,unencrypted=True,review_evidence="synthetic fixture")
        self.meta=dict(channel_id="Example.us",priority="P1")
        self.row=dict(url="https://example.org/public/live.m3u8")
    def test_exact(self):
        self.assertEqual(candidate(self.row,self.meta,self.rule)["status"],"test_only")
    def test_no_rule(self):
        self.assertEqual(select([(self.row,self.meta)],[],[]),[])
    def test_host_and_secret(self):
        for url in ("https://example.org.evil.test/public/live.m3u8","https://example.org/public/live.m3u8?token=x","https://user:pass@example.org/public/live.m3u8","https://example.org:444/public/live.m3u8"):
            self.assertIsNone(candidate(dict(url=url),self.meta,self.rule))
    def test_wrong_channel(self):
        self.assertIsNone(candidate(self.row,dict(channel_id="Other.us"),self.rule))
    def test_permission(self):
        self.assertIsNone(candidate(self.row,self.meta,dict(self.rule,technical_probe_allowed=False)))
    def test_dedup(self):
        self.assertEqual(len(select([(self.row,self.meta)]*2,[self.rule],[])),1)
        self.assertEqual(select([(self.row,self.meta)],[self.rule],[self.row]),[])
    def test_retention(self):
        with sqlite3.connect(":memory:") as db:
            row=dict(key="a",streams={"a"*64:["first"]})
            ingest(db,[row],"2026-12-09T12:00:00Z")
            ingest(db,[dict(key="b",streams={"b"*64:["second"]})],"2026-12-09T13:00:00Z")
            self.assertEqual(db.execute("SELECT COUNT(*) FROM candidates").fetchone()[0],2)
            ingest(db,[row],"2026-12-09T14:00:00Z")
            self.assertEqual(db.execute("SELECT first_seen,last_seen FROM candidates WHERE identity_key='a'").fetchone(),("2026-12-09T12:00:00Z","2026-12-09T14:00:00Z"))

    def test_automatic_without_rules(self):
        result=select([(self.row,self.meta)],[],[],automatic=True)
        self.assertEqual(len(result),1)
        self.assertEqual(result[0]["status"],"test_only")
    def test_automatic_rejects_credentials_and_local_targets(self):
        for url in ("https://example.org/public/live.m3u8?token=x","https://user:pass@example.org/public/live.m3u8","https://127.0.0.1/live.m3u8","https://service.local/live.m3u8"):
            self.assertEqual(select([(dict(url=url),self.meta)],[],[],automatic=True),[])
    def test_automatic_limit(self):
        rows=[(dict(url="https://example.org/public/"+str(i)+".m3u8"),self.meta) for i in range(12)]
        self.assertEqual(len(select(rows,[],[],limit=5,automatic=True)),5)
