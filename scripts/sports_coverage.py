"""Metadata-only family coverage; no stream addresses or entitlement inference."""
import json
import sqlite3
from pathlib import Path
from identity import sports_network, normalize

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

def football_readiness(inventory, latest_success, stable_success):
    """Metadata candidates, not evidence that a particular match is live."""
    from collections import defaultdict
    groups=defaultdict(set)
    ids=defaultdict(set)
    for row in inventory:
        if not (row.get("football_candidate") or "football" in (row.get("categories") or [])):
            continue
        group="english_metadata" if "eng" in (row.get("languages") or []) else "other_or_unknown"
        groups[group].update(row.get("streams") or {})
        if row.get("channel_id"):
            ids[group].add(row["channel_id"])
    return {k:dict(identities=len(ids[k]),candidate_hashes=len(groups[k]),
                   latest_short_success=len(groups[k]&latest_success),
                   latest_short_and_stable_success=len(groups[k]&latest_success&stable_success),
                   verified_live_matches=0,verified_commentary=0)
            for k in ("english_metadata","other_or_unknown")}

# Explicit reference-label crosswalk; reporting only, never merges stream/feed IDs.
PERSIAN_REFERENCE_IDS = {
    **{f"irib tv {n}": f"irib{n}.ir" for n in range(1, 5)},
    **{f"irib tv{n}": f"irib{n}.ir" for n in range(1, 5)},
    "irib nasim tv": "nasim.ir",
    "irib varzesh": "varzeshtv.ir",
    "ifilm persian": "ifilmpersian.ir",
    "tv itn": "tvitn.ir",
}

def reference_matches(index, inventory, label, key):
    matches=list(index.get(key(label), []))
    cid=PERSIAN_REFERENCE_IDS.get(key(label))
    if cid:
        for row in inventory:
            if str(row.get("channel_id") or "").casefold()==cid and row not in matches:
                matches.append(row)
    return matches

def persian_lineup_coverage(inventory, reference, latest_success, stable_success):
    """Exact names and aliases restricted to Persian metadata, no fuzzy feed merges."""
    from collections import defaultdict
    index=defaultdict(list)
    def key(name):
        import re
        return re.sub(r"\s+(?:hd|fhd|uhd|4k)$","",normalize(str(name or "").replace("+"," plus ")))
    for row in inventory:
        if not row.get("channel_id") or not (set(row.get("languages") or []) & {"fas","pes"}):
            continue
        for name in {row.get("name") or "",*(row.get("alt_names") or [])}:
            if key(name):
                index[key(name)].append(row)
    output=[]
    for label in reference["labels"]:
        rows=[r for r in reference_matches(index, inventory, label, key) if r.get('channel_id') and set(r.get('languages') or []) & {'fas','pes'}]
        ids={r["channel_id"] for r in rows}
        hashes={h for r in rows for h in r.get("streams",{})}
        output.append(dict(label=label,identity_count=len(ids),status="missing" if not ids else "ambiguous" if len(ids)>1 else "matched",
                           candidates=len(hashes),latest_short_success=len(hashes&latest_success),
                           latest_short_and_stable_success=len(hashes&latest_success&stable_success)))
    return output

def persian_discovery_gaps(inventory, reference, eligible, tested, latest_success, stable_success):
    """Separate exact-name discovery gaps from screening and playback gaps."""
    from collections import Counter, defaultdict
    index=defaultdict(list)
    def key(name):
        import re
        return re.sub(r"\s+(?:hd|fhd|uhd|4k)$","",normalize(str(name or "").replace("+"," plus ")))
    for row in inventory:
        for name in {row.get("name") or "",*(row.get("alt_names") or [])}:
            if key(name):
                index[key(name)].append(row)
    rows=[]
    for label in reference["labels"]:
        matches=reference_matches(index, inventory, label, key)
        resolved=[r for r in matches if r.get("channel_id") and set(r.get("languages") or []) & {"fas","pes"}]
        ids={r["channel_id"] for r in resolved}
        hashes={h for r in resolved for h in r.get("streams",{})}
        screened=hashes&eligible
        observed=screened&tested
        passed=screened&latest_success
        stable=passed&stable_success
        state=("identity_review" if matches else "not_catalogued") if not ids else (
            "ambiguous_identity" if len(ids)>1 else "no_eligible_candidate" if not screened else
            "stable_observed" if stable else "short_success" if passed else
            "untested_candidate" if screened-observed else "latest_checks_failed")
        rows.append(dict(label=label,state=state,identities=sorted(ids),candidate_hashes=len(hashes),
                         eligible=len(screened),untested=len(screened-observed),latest_success=len(passed),
                         stable_observed=len(stable),source_ids=sorted({s for r in resolved for sources in r.get("streams",{}).values() for s in sources})))
    return dict(counts=dict(Counter(r["state"] for r in rows)),rows=rows,
                note="Exact metadata only; source IDs are not independent origins. Latest observations are not freshness or permission guarantees.")

def quality_summary(rows):
    from collections import Counter
    from fractions import Fraction
    heights=Counter()
    high_fps=0
    for r in rows:
        height=r.get("height")
        heights["unknown" if not isinstance(height,int) else "2160+" if height>=2160 else "1080+" if height>=1080 else "720+" if height>=720 else "below720"]+=1
        try:
            high_fps+=float(Fraction(str(r.get("fps"))))>=49
        except (ValueError,ZeroDivisionError):
            pass
    return dict(samples=len(rows),height_bands=dict(heights),declared_fps_49_plus=high_fps)

def monitor_findings():
    result = {}
    for name in ("football", "iptv-execution"):
        try:
            payload = json.loads((ROOT / "data" / "monitoring" / f"{name}.json").read_text())
            findings = payload["findings"]
            if not isinstance(findings, list):
                raise ValueError("Findings must be a list")
        except (OSError, ValueError, KeyError, TypeError):
            result[name] = {"status": "unavailable", "findings": []}
            continue
        result[name] = {"status": "loaded", "as_of": payload.get("as_of"), "findings": findings}
    return result


def main():
    inventory=json.loads((ROOT/"reports/channel_inventory.json").read_text())
    reference=json.loads((ROOT/"data/sports_reference.json").read_text())
    with sqlite3.connect(ROOT/"data/health.sqlite") as db:
        successful={h for h, in db.execute("SELECT DISTINCT s.url_hash FROM streams s JOIN checks c ON s.id=c.stream_id WHERE c.success=1")}
        all_latest={}
        for h,ok in db.execute("SELECT s.url_hash,c.success FROM streams s JOIN checks c ON s.id=c.stream_id ORDER BY c.checked_at,c.id"):
            all_latest[h]=bool(ok)
        stable={h:bool(ok) for h,ok in db.execute("SELECT url_hash,success FROM stability_checks ORDER BY checked_at,id")}
        latest={}
        for h,ok,raw in db.execute("SELECT s.url_hash,c.success,c.result FROM streams s JOIN checks c ON s.id=c.stream_id WHERE s.priority='P1' ORDER BY c.checked_at,c.id"):
            latest[h]=(ok,json.loads(raw))
    report={"quality":quality_summary([r for ok,r in latest.values() if ok]),"basis":"Metadata family matches, not feed or rights verification","families":coverage(inventory,reference,successful)}
    report["football_readiness"]=football_readiness(inventory,{h for h,ok in all_latest.items() if ok},{h for h,ok in stable.items() if ok})
    lineup=json.loads((ROOT/"data/persian_network_reference.json").read_text())
    runtime=ROOT/"reports/eligible_candidate_hashes.json"
    if runtime.exists():
        eligible=set(json.loads(runtime.read_text()))
        from football_evidence import inventory_snapshot
        from datetime import datetime, timezone
        snapshot=inventory_snapshot(inventory,eligible,{h for h,ok in all_latest.items() if ok},{h for h,ok in stable.items() if ok},datetime.now(timezone.utc))
        (ROOT/"data/football_channel_snapshot.json").write_text(json.dumps(snapshot,separators=(",",":"))+"\n")
        report["persian_discovery_gaps"]=persian_discovery_gaps(inventory,lineup,eligible,set(all_latest),{h for h,ok in all_latest.items() if ok},{h for h,ok in stable.items() if ok})
    else:
        report["persian_discovery_gaps"]={"status":"eligibility_snapshot_unavailable"}
    requested=lineup.get("owner_priority_channels",{})
    if "persian_discovery_gaps" in report:
        gap_rows=report["persian_discovery_gaps"].get("rows",[])
        report["owner_priority_channels"]=[dict(label=label,priority=meta.get("priority"),
            preferred_group=meta.get("preferred_group"),
            coverage=next((row for row in gap_rows if row["label"].casefold()==label.casefold()),None))
            for label,meta in requested.items()]
    report["persian_lineup"]=persian_lineup_coverage(inventory,lineup,{h for h,ok in all_latest.items() if ok},{h for h,ok in stable.items() if ok})
    (ROOT/"reports/sports_coverage.json").write_text(json.dumps(report,indent=2)+"\n")
    monitoring = monitor_findings()
    (ROOT / "reports" / "monitor_review.json").write_text(json.dumps(monitoring, indent=2) + "\n")
    print(json.dumps({"sports_coverage":report}))
if __name__=="__main__":
    main()
