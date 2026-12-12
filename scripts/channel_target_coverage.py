"""Counts-only target coverage; no stream URLs or playback claims."""
import json
import re
from pathlib import Path
from datetime import datetime, timezone

ROOT=Path(__file__).resolve().parents[1]
ALIASES={"AFRA":["Afra Film","Afra Series","Afra TV"],"4U":["4U TV","4U Family"],"AVA":["AVA TV","AVA Family","AVA Series"],
"TRT":["TRT 1","TRT World","TRT Haber","TRT Spor","TRT Belgesel","TRT Çocuk","TRT Türk","TRT Müzik","TRT Avaz","TRT Kurdî","TRT Arabi","TRT 2"],
**{f"IRIB TV{i}":[f"IRIB {i}"] for i in range(1,7)}}
def norm(s):
    return re.sub(r"[^a-z0-9]","",s.casefold())
def coverage(config, playlist):
    rows=[]
    for line in playlist.splitlines():
        if not line.startswith("#EXTINF:"):
            continue
        # First comma outside quoted attributes separates the display name.
        match=re.match(r'^(?:[^",]|"[^"]*")*,(.*)$',line)
        if not match:
            continue
        name=re.sub(r"\s+\[[a-fA-F0-9]{8}\]$","",match.group(1)).strip()
        group=re.search(r'group-title="([^"]*)"',line)
        rows.append((name,group.group(1) if group else ""))
    targets=[]
    for group in config["groups"]:
        for target in group["names"]:
            keys={norm(x) for x in [target,target+" TV",*ALIASES.get(target,[])]}
            hits=[(n,g) for n,g in rows if norm(n) in keys]
            targets.append({"target":target,"priority":group["priority"],"matches":sorted({n for n,g in hits}),
                            "entries":len(hits),"recheck_entries":sum(g=="Test - Recheck" for n,g in hits)})
    return {"version":1,"source":"global-test.m3u","method":"Exact normalized labels and explicit aliases; not playback or rights proof",
            "entries":len(rows),"targets":targets,"matched_targets":sum(t["entries"]>0 for t in targets)}
def main():
    result=coverage(json.loads((ROOT/"config/channel_expansion_targets.json").read_text()),(ROOT/"global-test.m3u").read_text())
    inventory=json.loads((ROOT/"reports/channel_inventory.json").read_text())
    eligible=set(json.loads((ROOT/"reports/eligible_candidate_hashes.json").read_text()))
    for target in result["targets"]:
        name=target["target"]
        keys={norm(x) for x in [name,name+" TV",*ALIASES.get(name,[])]}
        matches=[row for row in inventory if row.get("channel_id") and norm(row.get("name") or "") in keys]
        hashes={h for row in matches for h in row.get("streams",{})}
        target["inventory_labels"]=sorted({row["name"] for row in matches})
        target["inventory_stream_count"]=len(hashes)
        target["eligible_stream_count"]=len(hashes & eligible)
    result["inventory_note"]="Exact display label matches among resolved identities; eligibility is technical screening, not approval or playback."
    result["checked_at"]=datetime.now(timezone.utc).isoformat()
    target=ROOT/"data/channel_target_snapshot.json"
    tmp=target.with_suffix(".tmp")
    tmp.write_text(json.dumps(result,indent=2)+"\n")
    tmp.replace(target)
if __name__=="__main__":
    main()
