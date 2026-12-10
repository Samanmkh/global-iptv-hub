"""History-aware bounded scheduling for technical probes."""
from datetime import datetime, timedelta, timezone
from collections import Counter
from urllib.parse import urlsplit

def plan(rows, history, limit, now=None):
    now=now or datetime.now(timezone.utc)
    fresh=[]
    retry=[]
    deferred=0
    for r in rows:
        h=history.get(r["id"])
        if not h:
            fresh.append(r)
            continue
        t=datetime.fromisoformat(h["checked_at"])
        interval=timedelta(hours=24 if h["success"] else 48)
        if now-t>=interval:
            retry.append(r)
        else:
            deferred+=1
    key=lambda r:(r.get("priority","P3"),r["id"])
    fresh.sort(key=key)
    retry.sort(key=lambda r:(history[r["id"]]["checked_at"],*key(r)))
    selected=[]
    used=set()
    hosts=Counter()
    # Spread traffic across origins; preserve capacity for lower priorities.
    def take(pool,n):
        count=0
        for r in pool:
            if count>=n or len(selected)>=limit:
                break
            if r["id"] in used:
                continue
            host=urlsplit(r["url"]).hostname
            if hosts[host]>=5:
                continue
            hosts[host]+=1
            used.add(r["id"])
            selected.append(r)
            count+=1
    # Refresh previously successful streams before the discovery queue fills the batch.
    take([r for r in retry if history[r["id"]]["success"]],limit//5)
    take([r for r in fresh if r.get("priority")=="P0"],limit//4)
    take([r for r in fresh if r.get("priority")=="P1"],limit//4)
    take([r for r in retry if not history[r["id"]]["success"]],limit//5)
    take([r for r in fresh if r.get("identity_status")=="unidentified"],limit//10)
    take([r for r in fresh if r.get("priority","P3") not in ("P0","P1")],limit//10)
    take(fresh,limit-len(selected))
    take(retry,limit-len(selected))
    return selected,dict(unseen=len(fresh),due=len(retry),deferred=deferred,selected_new=sum(r["id"] not in history for r in selected),selected_retry=sum(r["id"] in history for r in selected),selected_success_recheck=sum(r["id"] in history and history[r["id"]]["success"] for r in selected),selected_by_priority=dict(Counter(r.get("priority","P3") for r in selected)))
