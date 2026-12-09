"""Build an M3U from explicitly approved, recently healthy candidates only."""
import hashlib
import json
import sqlite3
import re
from pathlib import Path
from ranking import rank
from group_channels import groups
from probe_streams import eligible

ROOT=Path(__file__).resolve().parents[1]

def clean(value):
    return re.sub(r'[\x00-\x1f\x7f"]',' ',str(value or "")).strip()

def choose(rows, rankings):
    best={}
    for row in rows:
        r=rankings.get(row["id"],{})
        if row.get("status")!="approved" or not eligible(row) or r.get("state")!="healthy_candidate" or not r.get("latest_success"):
            continue
        if r.get("url_hash")!=hashlib.sha256(row["url"].encode()).hexdigest():
            continue
        if not row.get("channel_id") or not row.get("name"):
            continue
        key=(row["channel_id"],row.get("feed_id") or "")
        score=r.get("score") or 0
        if key not in best or (score,row["id"])>(best[key][0],best[key][1]["id"]):
            best[key]=(score,row)
    return [r for _,r in best.values()]

def render(rows):
    lines=["#EXTM3U"]
    for row in sorted(rows,key=lambda r:(r.get("priority","P3"),r["name"],r["id"])):
        name=clean(row["name"])
        cid=clean(row["channel_id"])
        for group in groups(row):
            lines.extend([f'#EXTINF:-1 tvg-id="{cid}" tvg-name="{name}" group-title="{clean(group)}",{name}',row["url"]])
    return "\n".join(lines)+"\n"

def main():
    rows=json.loads((ROOT/"config/approved_streams.json").read_text())["streams"]
    rankings={}
    with sqlite3.connect(ROOT/"data/health.sqlite") as db:
        for row in rows:
            current=db.execute("SELECT url_hash FROM streams WHERE id=?",(row["id"],)).fetchone()
            if not current:
                continue
            checks=[dict(checked_at=t,success=bool(ok),result=json.loads(result)) for t,ok,result in db.execute("SELECT checked_at,success,result FROM checks WHERE stream_id=?",(row["id"],))]
            rankings[row["id"]]=dict(rank(checks),url_hash=current[0])
    selected=choose(rows,rankings)
    target=ROOT/"reports"
    target.mkdir(exist_ok=True)
    # Never replace a usable playlist with an empty result.
    report={"selected":len(selected),"status":"ready_for_review" if selected else "no_eligible_streams","published":False}
    if selected:
        (target/"preview.m3u").write_text(render(selected),encoding="utf-8")
    (target/"playlist_summary.json").write_text(json.dumps(report)+"\n")
    print(json.dumps(report))
if __name__=="__main__":
    main()
