"""Counts-only target coverage; no stream URLs or playback claims."""
import json
import re
import sqlite3
from pathlib import Path
from datetime import datetime, timezone

ROOT=Path(__file__).resolve().parents[1]
ALIASES={"Cine Film":["CineFilm","Cine Film HD","Cine Film SD","Cine Film FHD","CineFilm HD"],"Cine Series":["CineSeries","Cine Series HD","Cine Series SD","Cine Series FHD","CineSeries HD"],"AFRA":["Afra Film","Afra Series","Afra TV"],"4U":["4U TV","4U Family","4U Plus","4U Plus TV"],"AVA":["AVA TV","AVA Family","AVA Series"],
"TRT":["TRT 1","TRT World","TRT Haber","TRT Spor","TRT Belgesel","TRT Çocuk","TRT Türk","TRT Müzik","TRT Avaz","TRT Kurdî","TRT Arabi","TRT 2"],
**{f"IRIB TV{i}":[f"IRIB {i}"] for i in range(1,7)}}
ALIASES.update({"HT Spor": ["HTSpor TV"], "Real Madrid TV": ["Real Madrid TV (Spanish)"],
                "Real Madrid TV English": ["Real Madrid TV English (adaptive)", "Real Madrid TV English (720p)"]})

def norm(s):
    return re.sub(r"[^a-z0-9]","",s.casefold().replace("+","plus"))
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
        recheck = (group is not None and group.group(1) == "Test - Recheck") or \
            ' x-iptv-recheck="true"' in line[:match.start(1) - 1]
        rows.append((name, recheck))
    targets=[]
    for group in config["groups"]:
        for target in group["names"]:
            keys={norm(x) for x in [target,target+" TV",*ALIASES.get(target,[])]}
            hits=[(n,g) for n,g in rows if norm(n) in keys]
            targets.append({"target":target,"priority":group["priority"],"matches":sorted({n for n,g in hits}),
                            "entries":len(hits),"recheck_entries":sum(recheck for _, recheck in hits)})
    return {"version":1,"source":"global-test.m3u","method":"Exact normalized labels and explicit aliases; not playback or rights proof",
            "entries":len(rows),"targets":targets,"matched_targets":sum(t["entries"]>0 for t in targets)}
def history_summary(db, hashes):
    """Aggregate exact-hash history without exposing URLs, IDs or raw errors."""
    reasons={"metadata_failed","missing_av_stream","decode_failed","timeout","probe_error"}
    summary={"tested":0,"untested":0,"latest_passed":0,"latest_failed":0,
             "attempts":0,"successes":0,"failure_reasons":{},"stable_latest_passed":0,
             "last_checked_at":None,"stable_latest_tested":0,
             "latest_failure_diagnostics":{"error_classes":{},"decoded_av":{},"exit_status":{},"class_evidence_missing":0,"error_details":{},"detail_evidence_missing":0,"zero_exit_both_av_with_stderr":0,"zero_exit_both_av_stderr_unknown":0}}
    for h in sorted(hashes):
        checks=db.execute("""SELECT c.checked_at,c.success,c.result FROM checks c
            JOIN streams s ON s.id=c.stream_id WHERE s.url_hash=?
            ORDER BY c.checked_at DESC,c.id DESC""",(h,)).fetchall()
        if checks:
            summary["tested"]+=1
            summary["attempts"]+=len(checks)
            summary["successes"]+=sum(bool(c[1]) for c in checks)
            checked,ok,raw=checks[0]
            if summary["last_checked_at"] is None or checked>summary["last_checked_at"]:
                summary["last_checked_at"]=checked
            summary["latest_passed" if ok else "latest_failed"]+=1
            if not ok:
                parsed={}
                try:
                    parsed=json.loads(raw)
                    reason=parsed.get("error") if isinstance(parsed,dict) else None
                except (ValueError,TypeError):
                    reason=None
                reason=reason if isinstance(reason,str) and reason in reasons else "unknown"
                counts=summary["failure_reasons"]
                counts[reason]=counts.get(reason,0)+1
                diagnostics=summary["latest_failure_diagnostics"]
                parsed=parsed if isinstance(parsed,dict) else {}
                classes=parsed.get("error_classes")
                allowed={"timestamp","corrupt_data","network","codec","other"}
                if isinstance(classes,list):
                    for cls in sorted({v for v in classes if isinstance(v,str) and v in allowed}):
                        bucket=diagnostics["error_classes"]
                        bucket[cls]=bucket.get(cls,0)+1
                else:
                    diagnostics["class_evidence_missing"]+=1
                details=parsed.get("error_details")
                allowed_details={"timestamp_order","timestamp_missing","decode_damage","hls_segment","muxer_output","audio_parameters","video_parameters","input_invalid","network_io","h264_buffering_sps","unclassified_line"}
                if isinstance(details,list):
                    for detail in sorted({v for v in details if isinstance(v,str) and v in allowed_details}):
                        bucket=diagnostics["error_details"]
                        bucket[detail]=bucket.get(detail,0)+1
                else:
                    diagnostics["detail_evidence_missing"]+=1
                if type(parsed.get("video_frames")) is int and type(parsed.get("audio_frames")) is int:
                    v,a=parsed["video_frames"]>0,parsed["audio_frames"]>0
                    av="both" if v and a else "video_only" if v else "audio_only" if a else "neither"
                else:
                    av="unknown"
                bucket=diagnostics["decoded_av"]
                bucket[av]=bucket.get(av,0)+1
                code=parsed.get("exit_code")
                status=("zero" if code==0 else "nonzero") if type(code) is int else "unknown"
                bucket=diagnostics["exit_status"]
                bucket[status]=bucket.get(status,0)+1
                if reason=="decode_failed" and av=="both" and status=="zero":
                    lines=parsed.get("error_lines")
                    if type(lines) is int and lines>0:
                        diagnostics["zero_exit_both_av_with_stderr"]+=1
                    else:
                        diagnostics["zero_exit_both_av_stderr_unknown"]+=1
        else:
            summary["untested"]+=1
        stable=db.execute("""SELECT success FROM stability_checks WHERE url_hash=?
            ORDER BY checked_at DESC,id DESC LIMIT 1""",(h,)).fetchone()
        if stable is not None:
            summary["stable_latest_tested"]+=1
            summary["stable_latest_passed"]+=int(bool(stable[0]))
    return summary

def main():
    result=coverage(json.loads((ROOT/"config/channel_expansion_targets.json").read_text()),(ROOT/"global-test.m3u").read_text())
    inventory=json.loads((ROOT/"reports/channel_inventory.json").read_text())
    eligible=set(json.loads((ROOT/"reports/eligible_candidate_hashes.json").read_text()))
    db=sqlite3.connect(f"file:{ROOT / 'data/health.sqlite'}?mode=ro",uri=True)
    for target in result["targets"]:
        name=target["target"]
        keys={norm(x) for x in [name,name+" TV",*ALIASES.get(name,[])]}
        matches=[row for row in inventory if row.get("channel_id") and norm(row.get("name") or "") in keys]
        hashes={h for row in matches for h in row.get("streams",{})}
        target["inventory_labels"]=sorted({row["name"] for row in matches})
        target["inventory_stream_count"]=len(hashes)
        target["eligible_stream_count"]=len(hashes & eligible)
        target["eligible_history"]=history_summary(db,hashes & eligible)
    db.close()
    result["history_note"]="Historical exact-hash checks for currently eligible sources only; latest outcomes are not live playback or retry schedule proof. Diagnostic classes can overlap; missing evidence is not a clean decode."
    result["inventory_note"]="Exact display label matches among resolved identities; eligibility is technical screening, not approval or playback."
    result["checked_at"]=datetime.now(timezone.utc).isoformat()
    target=ROOT/"data/channel_target_snapshot.json"
    tmp=target.with_suffix(".tmp")
    tmp.write_text(json.dumps(result,indent=2)+"\n")
    tmp.replace(target)
if __name__=="__main__":
    main()
