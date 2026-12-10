"""History-aware bounded scheduling for technical probes."""
from datetime import datetime, timedelta, timezone
from collections import Counter
from urllib.parse import urlsplit

def plan(rows, history, limit, now=None):
    now=now or datetime.now(timezone.utc)
    fresh=[]
    retry=[]
    deferred=0
    deferred_by_priority=Counter()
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
            deferred_by_priority[r.get("priority","P3")]+=1
    key=lambda r:(r.get("priority","P3"),r["id"])
    fresh.sort(key=key)
    retry.sort(key=lambda r:(history[r["id"]]["checked_at"],*key(r)))
    selected=[]
    used=set()
    hosts=Counter()
    host_blocked=set()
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
                host_blocked.add(r["id"])
                continue
            hosts[host]+=1
            used.add(r["id"])
            selected.append(r)
            count+=1
    # Refresh previously successful streams before the discovery queue fills the batch.
    good=[r for r in retry if history[r["id"]]["success"]]
    bad=[r for r in retry if not history[r["id"]]["success"]]
    take(sorted(good,key=lambda r:r.get("priority","P3")!="P0"),limit//5)
    before=len(selected)
    take([r for r in fresh if r.get("priority")=="P0"],limit//4)
    # Reuse unused Persian discovery capacity for due Persian retries.
    take([r for r in bad if r.get("priority")=="P0"],max(0,limit//4-(len(selected)-before)))
    take([r for r in fresh if r.get("priority")=="P1"],limit//4)
    take(bad,max(0,limit//5-sum(r["id"] in history and not history[r["id"]]["success"] for r in selected)))
    take([r for r in fresh if r.get("identity_status")=="unidentified"],limit//10)
    take([r for r in fresh if r.get("priority","P3") not in ("P0","P1")],limit//10)
    take(fresh,limit-len(selected))
    take(retry,limit-len(selected))
    inventory={p:dict(eligible=sum(r.get("priority","P3")==p for r in rows),unseen=sum(r.get("priority","P3")==p for r in fresh),due=sum(r.get("priority","P3")==p for r in retry),deferred=deferred_by_priority[p],selected=sum(r.get("priority","P3")==p for r in selected),host_blocked=sum(r.get("priority","P3")==p and r["id"] in host_blocked and r["id"] not in used for r in rows)) for p in ("P0","P1","P2","P3")}
    return selected,dict(inventory_by_priority=inventory,unseen=len(fresh),due=len(retry),deferred=deferred,selected_new=sum(r["id"] not in history for r in selected),selected_retry=sum(r["id"] in history for r in selected),selected_success_recheck=sum(r["id"] in history and history[r["id"]]["success"] for r in selected),selected_by_priority=dict(Counter(r.get("priority","P3") for r in selected)))
