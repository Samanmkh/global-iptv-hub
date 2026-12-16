"""History-aware bounded scheduling for technical probes."""
from datetime import datetime, timedelta, timezone
from collections import Counter
from urllib.parse import urlsplit

# Exact channel IDs only; unresolved names do not receive core priority.
CORE_IDS = frozenset(x.casefold() for x in (
    "IRIBTV1.ir", "IRIBTV2.ir", "IRIBTV3.ir", "IRIBTV4.ir", "IRIBTV5.ir",
    "IRIBNews.ir", "IRIBTV6.ir", "iFilm.ir", "iFilmPersian.ir", "NasimTV.ir",
    "TamashaTV.ir", "VarzeshTV.ir", "BBCPersian.uk", "IranInternational.uk",
    "ManotoTV.uk", "Manoto.uk", "VOAPersian.us", "RadioFarda.us",
    "TVITN.ir", "IranTVNetwork.us", "IRIB1.ir", "IRIB2.ir", "IRIB3.ir",
    "IRIB4.ir", "IRIB5.ir", "IRIB6.ir", "Nasim.ir", "Tamasha.ir",
    "IRIBMostanad.ir", "IRIBOmid.ir", "GEMPixel.tr", "AVASeries.ir", "AVAFamily.ir"
))

def persian_rank(row):
    cid = str(row.get("channel_id") or "").casefold()
    if cid in CORE_IDS:
        return 0
    return 1

def mark_international_targets(rows, inventory, groups):
    """Prioritize resolved, exact display names for testing only."""
    targets = {name.casefold() for group in groups if group["priority"] == "P1"
               for name in group["names"] if name not in {"HT Spor", "Tivibu Spor"}}
    targets.update({"espn", "espn 3", "espn 4", "l’équipe", "l'équipe",
                    "bein sports 1 english", "bein sports 2 english", "bein sports 3 english"})
    wanted = {(item["channel_id"], digest) for item in inventory
              if item.get("channel_id") and item.get("country") != "TR"
              and (item.get("name") or "").strip().casefold() in targets
              for digest in item["streams"]}
    import hashlib
    for row in rows:
        if row.get("priority") != "P0" and (row.get("channel_id"), hashlib.sha256(row["url"].encode()).hexdigest()) in wanted:
            row.update(priority="P1", international_target=True)


def plan(rows, history, limit, now=None, recent_media=None):
    now=now or datetime.now(timezone.utc)
    recent_media=recent_media or set()
    def recent(r):
        return r.get('priority') in ('P2','P3') and (r.get('channel_id'),r.get('feed_id') or '') in recent_media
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
        interval=timedelta(hours=24 if h["success"] else (6 if h.get("successes",0)>0 else 48))
        if now-t>=interval:
            retry.append(r)
        else:
            deferred+=1
            deferred_by_priority[r.get("priority","P3")]+=1
    key=lambda r:(r.get("priority","P3"),persian_rank(r) if r.get("priority")=="P0" else 1,r["id"])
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
    take(sorted(good,key=lambda r:(r.get("priority","P3")!="P0",persian_rank(r) if r.get("priority")=="P0" else 1)),limit//5)
    before=len(selected)
    take([r for r in fresh if r.get("priority")=="P0"],limit//4)
    # Reuse unused Persian discovery capacity for due Persian retries.
    take(sorted((r for r in bad if r.get("priority")=="P0"),key=persian_rank),min(limit//10,max(0,limit//4-(len(selected)-before))) if fresh else max(0,limit//4-(len(selected)-before)))
    before=len(selected)
    # Use part of the existing sports budget, retaining cooldowns and host caps.
    take([r for r in fresh + bad if r.get("priority")=="P1" and r.get("international_target")],limit//8)
    take([r for r in fresh if r.get("priority")=="P1"],limit//4-(len(selected)-before))
    sports_retries = sorted(
        (r for r in bad if r.get("priority") == "P1"),
        key=lambda r: (not bool(history[r["id"]].get("successes")), history[r["id"]]["checked_at"]),
    )
    take(sports_retries, max(0, limit//4 - (len(selected) - before)))
    # Restore previously working streams before never-successful retries.
    bad.sort(key=lambda r:(not bool(history[r["id"]].get("successes",0)),history[r["id"]]["checked_at"],*key(r)))
    take(bad,max(0,limit//5-sum(r["id"] in history and not history[r["id"]]["success"] for r in selected)))
    take([r for r in fresh if r.get("identity_status")=="unidentified"],limit//10)
    # At most five percent of capacity, within the existing lower-priority allocation.
    before_media=len(selected)
    take([r for r in fresh if recent(r)],limit//20)
    media_selected=len(selected)-before_media
    take([r for r in fresh if r.get("priority","P3") not in ("P0","P1")],limit//10-media_selected)
    take(fresh,limit-len(selected))
    take(retry,limit-len(selected))
    inventory={p:dict(eligible=sum(r.get("priority","P3")==p for r in rows),unseen=sum(r.get("priority","P3")==p for r in fresh),due=sum(r.get("priority","P3")==p for r in retry),deferred=deferred_by_priority[p],selected=sum(r.get("priority","P3")==p for r in selected),host_blocked=sum(r.get("priority","P3")==p and r["id"] in host_blocked and r["id"] not in used for r in rows)) for p in ("P0","P1","P2","P3")}
    return selected,dict(recent_media_reserved_selected=media_selected,inventory_by_priority=inventory,unseen=len(fresh),due=len(retry),deferred=deferred,selected_new=sum(r["id"] not in history for r in selected),selected_retry=sum(r["id"] in history for r in selected),selected_success_recheck=sum(r["id"] in history and history[r["id"]]["success"] for r in selected),selected_by_priority=dict(Counter(r.get("priority","P3") for r in selected)))
