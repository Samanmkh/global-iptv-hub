"""Rank only measured playback evidence; scores are provisional, not TV certification."""
from datetime import datetime, timezone

def rank(checks, now=None):
    now=now or datetime.now(timezone.utc)
    checks=sorted(checks,key=lambda x:x["checked_at"],reverse=True)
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
    return {"score":score,"state":state,"observations":len(recent),"success_rate":round(rate,4),"latest_success":bool(latest["success"]),"height":height,"tv_compatibility":"untested","startup_latency":"unmeasured","publication_approved":False}
