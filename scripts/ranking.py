"""Rank only measured playback evidence; scores are provisional, not TV certification."""
from datetime import datetime, timezone

def rank(checks, now=None):
    now=now or datetime.now(timezone.utc)
    checks=sorted((c for c in checks if datetime.fromisoformat(c["checked_at"])<=now),key=lambda x:datetime.fromisoformat(x["checked_at"]),reverse=True)
    # Keep one independent observation per six-hour UTC bucket.
    buckets={}
    for c in checks:
        age=(now-datetime.fromisoformat(c["checked_at"])).total_seconds()
        if 0<=age<=30*86400:
            t=datetime.fromisoformat(c["checked_at"])
            buckets.setdefault(int(t.timestamp())//21600,c)
    recent=list(buckets.values())
    if not recent:
        return {"score":None,"state":"untested","observations":0}
    latest=checks[0]
    good=[c for c in recent if c["success"]]
    rate=len(good)/len(recent)
    # Conservative prior: two hypothetical observations, one successful.
    reliability=(len(good)+1)/(len(recent)+2)
    data=latest["result"]
    height=data.get("height") or 0
    quality=min(1,height/1080)
    av=float(bool(data.get("video") and data.get("audio") and latest["success"]))
    # Metadata response is a proxy, not actual startup time.
    ms=data.get("metadata_ms")
    response=max(0,1-ms/10000) if isinstance(ms,(int,float)) else None
    parts=[(40,reliability),(25,quality),(15,av)]
    if response is not None:
        parts.append((10,response))
    score=round(100*sum(w*v for w,v in parts)/sum(w for w,v in parts),2)
    age=(now-datetime.fromisoformat(latest["checked_at"])).total_seconds()
    state="provisional"
    if not latest["success"]:
        state="retry_required"
    elif age>48*3600:
        state="stale"
    elif len(recent)>=5 and rate>=0.8:
        state="healthy_candidate"
    return {"score":score,"state":state,"observations":len(recent),"success_rate":round(rate,4),"latest_success":bool(latest["success"]),"height":height,"measured_fps":data.get("measured_fps") if latest["success"] and age<=48*3600 else None,"tv_compatibility":"untested","startup_ms":data.get("startup_ms") if latest["success"] and age<=48*3600 else None,"startup_latency":"runner_first_av" if latest["success"] and age<=48*3600 and data.get("startup_ms") is not None else "unmeasured","publication_approved":False}

def quality_preview(base, stability=None, tv_status=None, startup_ms=None, measured_fps=None):
    """Provisional weighted score. Unknown observations contribute no points."""
    from math import isfinite
    def numeric(x):
        return isinstance(x,(int,float)) and not isinstance(x,bool) and isfinite(x) and x>=0
    components={}
    if stability is not None:
        components["sustained"]=35*float(stability is True)
    if numeric(base.get("success_rate")) and base.get("observations",0)>0:
        n=base["observations"]
        components["history"]=25*min(1,(base["success_rate"]*n+1)/(n+2))
    if numeric(base.get("height")) and base["height"]>0:
        components["resolution"]=15*min(1,base["height"]/1080)
    if tv_status in ("played","stalled","no_playback"):
        components["tv"]=10*float(tv_status=="played")
    if numeric(startup_ms):
        components["startup"]=10*max(0,1-startup_ms/10000)
    if numeric(measured_fps):
        components["fps"]=5*min(1,measured_fps/50)
    weights={"sustained":35,"history":25,"resolution":15,"tv":10,"startup":10,"fps":5}
    return dict(score=round(sum(components.values()),2),evidence_weight=sum(weights[k] for k in components),
                missing=[k for k in weights if k not in components],components=components,
                state="preview_only",publication_approved=False)

def decoded_frame_rate(framehash, min_span=3):
    """Decoded video frames per media second, not realtime throughput or unique motion."""
    from fractions import Fraction
    from collections import defaultdict
    import re
    timebases={}
    intervals=defaultdict(set)
    for line in framehash.splitlines():
        match=re.fullmatch(r"#tb\s+(\d+):\s*(\d+/\d+)\s*",line)
        if match:
            try:
                timebases[int(match[1])]=Fraction(match[2])
            except (ValueError,ZeroDivisionError):
                continue
        elif line and not line.startswith("#"):
            fields=line.split(",")
            try:
                idx,pts,duration=int(fields[0]),int(fields[2]),int(fields[3])
                if duration>0:
                    intervals[idx].add((pts,duration))
            except (IndexError,ValueError):
                continue
    # The probe explicitly maps video first, audio second.
    rows=sorted(intervals[0])
    tb=timebases.get(0)
    if not tb or tb<=0 or len(rows)<2:
        return None
    span=(max(p+d for p,d in rows)-rows[0][0])*tb
    if span<min_span or span>30:
        return None
    return round(float(len(rows)/span),3)
