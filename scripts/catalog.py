"""Durable hash-only candidate catalog; raw URLs stay out of public artifacts."""
import json
import sqlite3
from pathlib import Path
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[1]

def ingest(db, records, now):
    db.executescript("""
    CREATE TABLE IF NOT EXISTS candidates(
      url_hash TEXT NOT NULL, identity_key TEXT NOT NULL,
      channel_id TEXT, feed_id TEXT, priority TEXT, metadata TEXT NOT NULL,
      first_seen TEXT NOT NULL,last_seen TEXT NOT NULL,
      PRIMARY KEY(url_hash,identity_key));
    CREATE INDEX IF NOT EXISTS candidate_priority ON candidates(priority,last_seen);
    """)
    for row in records:
        meta={k:v for k,v in row.items() if k!="streams"}
        for h,sources in row["streams"].items():
            if len(h)!=64 or any(c not in "0123456789abcdef" for c in h):
                raise ValueError("Invalid hash")
            payload=json.dumps(dict(meta,sources=sources),ensure_ascii=False)
            db.execute("""INSERT INTO candidates VALUES(?,?,?,?,?,?,?,?)
              ON CONFLICT(url_hash,identity_key) DO UPDATE SET
              channel_id=excluded.channel_id,feed_id=excluded.feed_id,
              priority=excluded.priority,metadata=excluded.metadata,last_seen=excluded.last_seen""",
              (h,row["key"],row.get("channel_id"),row.get("feed_id"),row.get("priority","P3"),payload,now,now))
    return {"candidate_links":db.execute("SELECT COUNT(DISTINCT url_hash) FROM candidates").fetchone()[0],
            "identity_links":db.execute("SELECT COUNT(*) FROM candidates").fetchone()[0],
            "seen_this_run":db.execute("SELECT COUNT(DISTINCT url_hash) FROM candidates WHERE last_seen=?",(now,)).fetchone()[0]}

def main():
    records=json.loads((ROOT/"reports/channel_inventory.json").read_text())
    path=ROOT/"data/catalog.sqlite"
    path.parent.mkdir(exist_ok=True)
    with sqlite3.connect(path) as db:
        report=ingest(db,records,datetime.now(timezone.utc).isoformat())
    (ROOT/"reports/catalog_summary.json").write_text(json.dumps(report)+"\n")
    print(json.dumps(report))
if __name__=="__main__":
    main()
