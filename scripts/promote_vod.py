"""Promote explicitly reviewed exact VOD candidates from technical history.
Keep technical success separate from identity and publication approval.
"""
import json
import re
import hashlib
import math
from datetime import datetime, timezone, timedelta
from pathlib import Path
from urllib.parse import urlsplit
from playlist_guard import atomic_write
from build_vod import render
from vod_review_queue import license_hint

ROOT=Path(__file__).resolve().parents[1]
CLIP=re.compile(r"(?i)(?:^|[^a-z])(?:trailer|teaser|preview|sample|excerpt|clip)(?:[^a-z]|$)")

def classify(record):
    c=record.get("candidate",{})
    duration=record.get("duration")
    if not record.get("success"):
        return "technical_failure"
    if not isinstance(duration,(int,float)) or not math.isfinite(duration):
        return "unknown_duration"
    if CLIP.search(" ".join(str(c.get(k,"")) for k in ("title","archive_id","url"))):
        return "clip_or_trailer"
    if c.get("kind")=="series_review":
        return "series_identity_review"
    if duration<2400:
        return "short_or_episode_review"
    if duration>18000:
        return "long_or_collection_review"
    if record.get("codec")!="h264" or record.get("audio_codec")!="aac":
        return "codec_review"
    return "feature_length_candidate"

def select(history, approvals, now):
    selected=[]
    report={}
    seen=set()
    def quality(item):
        key,record=item
        def dimension(name):
            value=record.get(name)
            return value if isinstance(value,(int,float)) and math.isfinite(value) else 0
        return (-dimension("height"),-dimension("width"),key)
    for key,record in sorted(history.items(),key=quality):
        status=classify(record)
        approval=approvals.get(key,{})
        c=record.get("candidate",{})
        if status=="feature_length_candidate" and approval.get("approved") is True:
            url=c.get("url","")
            p=urlsplit(url)
            try:
                age=now-datetime.fromisoformat(record["checked_at"])
                fresh=timedelta(0)<=age<=timedelta(days=7)
            except (TypeError,ValueError,KeyError):
                fresh=False
            if not (fresh and p.scheme=="https" and p.hostname=="archive.org" and p.path.startswith("/download/") and not any((p.query,p.fragment,p.username,p.password)) and hashlib.sha256(url.encode()).hexdigest()==key and approval.get("url")==url and approval.get("title") and approval.get("rights_basis") and approval.get("identity_reference") and license_hint(c.get("license_claim"))):
                status="approval_or_freshness_mismatch"
            elif approval.get("work_id") in seen or not approval.get("work_id"):
                status="duplicate_or_missing_identity"
            else:
                seen.add(approval["work_id"])
                selected.append(dict(id=key,kind="movie",title=approval["title"],url=url,source=c["source"],rights_basis=approval["rights_basis"],group="Classic Movies",approved=True))
                status="selected"
        report[key]=status
    return selected,report

def main():
    history=json.loads((ROOT/"data/vod_review_health.json").read_text())["history"]
    approvals=json.loads((ROOT/"config/vod_publication_approvals.json").read_text())["entries"]
    rows,report=select(history,approvals,datetime.now(timezone.utc))
    # Rebuild only the generated supplement; original pilot outputs are independently maintained.
    supplement=render(rows,"movie")
    for name in ("movies-test.m3u","vod-test.m3u"):
        path=ROOT/name
        original=path.read_text(encoding="utf-8")
        if not original.startswith("#EXTM3U\n"):
            raise ValueError("Invalid pilot output")
        atomic_write(path,original.rstrip("\n")+"\n"+supplement.split("\n",1)[1])
    summary=dict(selected=len(rows),classifications=report)
    atomic_write(ROOT/"data/vod_promotion_report.json",json.dumps(summary,indent=2)+"\n")
    print(json.dumps({"vod_promotion":summary}))

if __name__=="__main__":
    main()
