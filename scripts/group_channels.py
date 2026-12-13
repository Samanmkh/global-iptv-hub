"""Generate group memberships from candidate metadata, without publishing streams."""
import argparse
import json
from collections import Counter
from pathlib import Path

from irib_channels import IRIB_GROUP, is_irib

ROOT=Path(__file__).resolve().parents[1]
TOPICS={"news":"News","movies":"Movies","series":"Series","sports":"Sports","football":"Football","documentary":"Documentary","kids":"Kids","music":"Music","travel":"Travel","cooking":"Cooking","education":"Education","entertainment":"Entertainment","general":"General","science":"Science","culture":"Culture","local":"Local TV","lifestyle":"Lifestyle","nature":"Nature & Wildlife","history":"History","business":"Business","religious":"Religious","shopping":"Shopping","animation":"Animation","weather":"Weather","comedy":"Comedy","auto":"Automotive"}

def groups(row):
    if is_irib(row):
        return [IRIB_GROUP]
    country=(row.get("country") or "UNKNOWN").upper()
    langs=set(row.get("languages") or [])
    topics={TOPICS[c] for c in row.get("categories",[]) if c in TOPICS} or {"Unclassified"}
    if row.get("football_candidate"):
        topics.update(("Football","Sports"))
    out={country+" - "+t for t in topics}
    if langs&{"fas","pes"}:
        out.update("IR - "+t for t in topics)
    for prefix, codes in (("EN",{"eng"}),("FA",{"fas","pes"})):
        if langs&codes:
            out.update(prefix+" - "+t for t in topics)
    network=row.get("network")
    if isinstance(network, str) and network.strip().casefold() == "irib":
        network = None
    if network and isinstance(network,str):
        network=" ".join(network.split())
        if network:
            out.add(country+" - "+network+" Group")
            if langs&{"fas","pes"}:
                out.add("FA - "+network+" Group")
                out.add("IR - "+network+" Group")
    if "Sports" in topics:
        out.add("WORLD - Sports")
        if network and isinstance(network,str):
            out.add("WORLD - Sports - "+network)
    if "Football" in topics:
        out.add("WORLD - Football")
    return sorted(out)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--input",type=Path,default=ROOT/"reports/channel_inventory.json")
    p.add_argument("--output",type=Path,default=ROOT/"reports/group_summary.json")
    args=p.parse_args()
    records=json.loads(args.input.read_text(encoding="utf-8"))
    counts=Counter()
    seen=set()
    for row in records:
        key=row["key"]
        for group in groups(row):
            if (key,group) not in seen:
                counts[group]+=1
                seen.add((key,group))
    report={"candidate_records":len(records),"groups":dict(sorted(counts.items())),"memberships":sum(counts.values()),"published_streams":0}
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"groups":len(counts),"memberships":sum(counts.values()),"published_streams":0}))
if __name__=="__main__":
    main()
