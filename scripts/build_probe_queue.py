"""Join reviewed test candidates to collected metadata, without exporting unknown URLs."""
import hashlib
import json
from pathlib import Path
from group_channels import groups
ROOT=Path(__file__).resolve().parents[1]

def build_queue(records, candidates):
    index={}
    for row in records:
        for h in row.get("streams",{}):
            index.setdefault(h,[]).append(row)
    out=[]
    seen=set()
    for row in candidates:
        h=hashlib.sha256(row["url"].encode()).hexdigest()
        if h in seen:
            continue
        seen.add(h)
        matches=index.get(h,[])
        exact=[m for m in matches if m.get("channel_id")==row.get("channel_id")]
        match=exact[0] if len(exact)==1 else None
        entry={k:row[k] for k in ("id","channel_id","priority","status") if k in row}
        entry.update(url_hash=h,matched=bool(match),ambiguous=len(exact)>1,groups=groups(match) if match else [])
        if match:
            entry.update(name=match.get("name"),country=match.get("country"),languages=match.get("languages",[]),feed_id=match.get("feed_id"))
        out.append(entry)
    return out

def main():
    records=json.loads((ROOT/"reports/channel_inventory.json").read_text())
    candidates=[]
    for name in ("approved_streams.json","pilot_streams.json"):
        candidates+=json.loads((ROOT/"config"/name).read_text())["streams"]
    queue=build_queue(records,candidates)
    (ROOT/"reports/probe_queue.json").write_text(json.dumps(queue,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps({"queue_entries":len(queue),"matched":sum(r["matched"] for r in queue),"ambiguous":sum(r["ambiguous"] for r in queue)}))
if __name__=="__main__":
    main()
