"""Metadata-only family coverage; no stream addresses or entitlement inference."""
import json
import sqlite3
from pathlib import Path
from identity import sports_network

ROOT=Path(__file__).resolve().parents[1]

def coverage(inventory, reference, successful):
    report=[]
    for family in reference["families"]:
        name=family["name"]
        brand=sports_network(name) or name
        if name=="SuperSport Albania":
            brand="SuperSport"
        rows=[r for r in inventory if sports_network(r.get("name"))==brand or r.get("network")==brand]
        if name=="SuperSport Albania":
            rows=[r for r in rows if r.get("country")=="AL"]
        elif name=="SuperSport":
            rows=[r for r in rows if r.get("country")!="AL"]
        hashes={h for r in rows for h in r.get("streams",{})}
        report.append(dict(family=name,metadata_records=len(rows),candidate_hashes=len(hashes),
                           historical_short_successes=len(hashes&successful),
                           countries=sorted({r.get("country") or "unknown" for r in rows})))
    return report

def main():
    inventory=json.loads((ROOT/"reports/channel_inventory.json").read_text())
    reference=json.loads((ROOT/"data/sports_reference.json").read_text())
    with sqlite3.connect(ROOT/"data/health.sqlite") as db:
        successful={h for h, in db.execute("SELECT DISTINCT s.url_hash FROM streams s JOIN checks c ON s.id=c.stream_id WHERE c.success=1")}
    report={"basis":"Metadata family matches, not feed or rights verification","families":coverage(inventory,reference,successful)}
    (ROOT/"reports/sports_coverage.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps({"sports_coverage":report}))
if __name__=="__main__":
    main()
