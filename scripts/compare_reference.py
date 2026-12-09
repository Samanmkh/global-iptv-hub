"""Compare screenshot labels against inventory and technical health, without URLs."""
import json
import re
import sqlite3
from collections import defaultdict, Counter
from identity import normalize
from validate_sources import ROOT

def label_key(label):
    label=re.sub(r"\*+$","",label).strip()
    label=re.sub(r"\s+(?:HD|HEVC|FHD|UHD|4K)$","",label,flags=re.I)
    key=normalize(label)
    key=re.sub(r"\b(tv)\s*(\d+)\b",r"\1 \2",key)
    return key

def compare(reference, inventory, successful):
    index=defaultdict(list)
    for item in inventory:
        if item.get("channel_id"):
            for name in {label_key(n) for n in [item.get("name") or "",*(item.get("alt_names") or [])] if n}:
                index[name].append(item)
    results=[]
    for row in reference["iran_rows"]:
        if row["kind"]!="stream_label":
            continue
        matches=index.get(label_key(row["label"]),[])
        # Persian reference must not silently resolve to unrelated same-name channels.
        matches=[r for r in matches if r.get("country")=="IR" or set(r.get("languages") or []) & {"fas","pes"} or not r.get("country")]
        ids={r["channel_id"] for r in matches}
        state="missing" if not ids else "ambiguous" if len(ids)>1 else "matched"
        if row.get("uncertain"):
            state="uncertain"
        hashes={h for r in matches for h in r.get("streams",{})}
        results.append(dict(row=row["row"],label=row["label"],state=state,
            channel_ids=sorted(ids),feed_count=len(matches),candidate_streams=len(hashes),
            ever_successful_streams=len(hashes&successful),quality_verified=False))
    return results

def main():
    reference=json.loads((ROOT/"data/novin_reference.json").read_text())
    inventory=json.loads((ROOT/"reports/channel_inventory.json").read_text())
    with sqlite3.connect(ROOT/"data/health.sqlite") as db:
        successful={r[0] for r in db.execute("SELECT DISTINCT s.url_hash FROM streams s JOIN checks c ON s.id=c.stream_id WHERE c.success=1")}
    rows=compare(reference,inventory,successful)
    report=dict(counts=dict(Counter(r["state"] for r in rows)),matched_with_success=sum(r["state"]=="matched" and r["ever_successful_streams"]>0 for r in rows),rows=rows,note="Name-level candidates only; no feed, quality, current availability or publication approval inferred.")
    (ROOT/"reports/novin_coverage.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps({k:v for k,v in report.items() if k!="rows"}))
if __name__=="__main__":
    main()
