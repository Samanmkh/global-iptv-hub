"""Independent diagnostics for explicitly test-authorized public streams."""
import json
import hashlib
from pathlib import Path
from urllib.parse import urlsplit
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from probe_streams import eligible, probe
from stability import decode_check

ROOT=Path(__file__).resolve().parents[1]
LIMIT=4
DURATION=300

def select(candidates, requested):
    """Exact reviewed IDs and diagnostic access only; publication status is independent."""
    ids=set(requested)
    out=[]
    seen=set()
    for row in candidates:
        if row.get("id") not in ids:
            continue
        if row.get("diagnostic_test_authorized") is not True or not eligible(row):
            continue
        url=row["url"]
        if url in seen:
            continue
        seen.add(url)
        out.append(row)
    return sorted(out,key=lambda row:row["id"])[:LIMIT]

def diagnose(row, short_probe=probe, sustained_probe=decode_check):
    url=row["url"]
    short=short_probe(url)
    # Even a failed strict probe can be examined if both tracks decoded.
    both=bool(short.get("video") and short.get("audio"))
    long=None
    if both and short.get("exit_code")==0:
        long=sustained_probe(url,DURATION,True)
    safe_short={k:short[k] for k in ("success","video","audio","exit_code","error_lines","error_classes","error_details","video_frames","audio_frames","metadata_ms","elapsed_ms","width","height","video_codec","audio_codec","transport_profile") if k in short}
    safe_long=None if long is None else {k:long[k] for k in ("success","media_seconds","elapsed_seconds","startup_seconds","longest_progress_gap","realtime_ok","freeze_events","freeze_review","timeout","media_wall_ratio","duration") if k in long}
    return {"id":row["id"],"short":safe_short,"sustained":safe_long,
            "status":"diagnostic_only","device_verified":False}

def main():
    candidates=[]
    for name in ("approved_streams.json","pilot_streams.json"):
        candidates.extend(json.loads((ROOT/"config"/name).read_text())["streams"])
    requested=json.loads((ROOT/"config/target_diagnostic_ids.json").read_text())["ids"]
    rows=select(candidates,requested)
    with ThreadPoolExecutor(max_workers=2) as pool:
        results=list(pool.map(diagnose,rows))
    report={"version":1,"checked_at":datetime.now(timezone.utc).isoformat(),
            "selected":len(rows),"requested":len(set(requested)),
            "status":"completed" if rows else "no_test_authorized_candidates",
            "duration":DURATION,"results":results,"publication_changed":False}
    path=ROOT/"reports/target_live_diagnostics.json"
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(report,indent=2)+"\n")

if __name__=="__main__":
    main()
