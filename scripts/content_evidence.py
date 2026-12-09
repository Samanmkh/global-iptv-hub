"""Conservative exact-frame evidence. No raw media or automatic channel merging."""
import re
import json
import sqlite3
from collections import defaultdict
from itertools import combinations
from datetime import datetime
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]

def sample_hashes(frames):
    out={"video":[],"audio":[]}
    for row in frames:
        if len(row)<6:
            continue
        kind={"0":"video","1":"audio"}.get(row[0].strip())
        value=row[-1].strip().lower()
        if kind and re.fullmatch(r"[0-9a-f]{64}",value):
            out[kind].append(value)
    # Unique, bounded, deterministic samples distributed across the decoded window.
    return {k:list(dict.fromkeys(v))[::max(1,(len(set(v))+63)//64)][:64] for k,v in out.items()}

def proposals(rows):
    # Only compare temporally close successful probes; shared content is not channel identity.
    index=defaultdict(set)
    by_id={r["id"]:r for r in rows}
    for r in rows:
        for h in set(r["evidence"].get("video",[])):
            index[h].add(r["id"])
    pairs=defaultdict(int)
    for ids in index.values():
        if len(ids)>20:
            continue
        for a,b in combinations(sorted(ids),2):
            pairs[a,b]+=1
    out=[]
    for (a,b),count in sorted(pairs.items()):
        ra,rb=by_id[a],by_id[b]
        if abs((datetime.fromisoformat(ra["checked_at"])-datetime.fromisoformat(rb["checked_at"])).total_seconds())>120:
            continue
        audio=len(set(ra["evidence"].get("audio",[])) & set(rb["evidence"].get("audio",[])))
        if count>=5 and audio>=5:
            out.append(dict(first=a,second=b,shared_video_hashes=count,shared_audio_hashes=audio,status="review_only"))
    return out

def main():
    rows=[]
    with sqlite3.connect(ROOT/"data/health.sqlite") as db:
        for sid,t,result in db.execute("SELECT stream_id,checked_at,result FROM checks WHERE success=1 ORDER BY checked_at DESC,id DESC"):
            r=json.loads(result)
            if r.get("content_evidence"):
                rows.append(dict(id=sid,checked_at=t,evidence=r["content_evidence"],language_tags=r.get("audio_language_tags",[])))
    latest=list({r["id"]:r for r in reversed(rows)}.values())
    report=dict(sampled_streams=len(latest),language_tagged=sum(bool(r["language_tags"]) for r in latest),candidates=proposals(latest),note="Exact frame hashes are weak evidence across encodes and timing offsets; no automatic merges or verified spoken language.")
    (ROOT/"reports/content_evidence.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps({k:v for k,v in report.items() if k!="candidates"}|{"candidate_pairs":len(report["candidates"])}))
if __name__=="__main__":
    main()
