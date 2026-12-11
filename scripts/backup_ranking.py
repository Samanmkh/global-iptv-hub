"""Conservative preview of distinct-host options; not automatic failover."""
def choose_hosts(candidates):
    eligible=[c for c in candidates if c.get("latest_success")
              and c.get("state") in ("healthy_candidate","provisional")
              and c.get("stability") is not False
              and c.get("tv_status") not in ("stalled","no_playback")]
    ordered=sorted(eligible,key=lambda c:(c.get("stability") is not True,
                 c.get("tv_status")!="played",c["state"]!="healthy_candidate",
                 -(c.get("score") or 0),c["id"]))
    distinct=[]
    hosts=set()
    for c in ordered:
        host=c.get("host_key")
        if host and host not in hosts:
            hosts.add(host)
            distinct.append(c["id"])
    return distinct
