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

def reviewed_selection(candidates, origin_reviews):
    """Choose up to three technically eligible healthy options with reviewed origin diversity.
    Origin labels are explicit human-reviewed evidence, never inferred from host names.
    The result is a review recommendation, not automatic failover or publication.
    """
    eligible=[c for c in candidates if c.get("status") in ("approved","test_only")
              and c.get("latest_success") is True
              and c.get("state")=="healthy_candidate"
              and c.get("stability") is True
              and c.get("tv_status") not in ("stalled","no_playback")
              and c.get("host_key") and c.get("channel_id")]
    if not eligible:
        return dict(main=None,backups=[],state="no_technical_stable_candidate")
    identities={(c["channel_id"],c.get("feed_id") or "") for c in eligible}
    if len(identities)!=1:
        return dict(main=None,backups=[],state="mixed_feed_review_required")
    ordered=sorted(eligible,key=lambda c:(c.get("tv_status")!="played",
                   -(c.get("score") or 0),c["id"]))
    main=ordered[0]
    def origin(c):
        review=origin_reviews.get(c["id"],{})
        if (review.get("reviewed") is True and review.get("evidence")
                and review.get("channel_id")==c["channel_id"]
                and (review.get("feed_id") or "")==(c.get("feed_id") or "")
                and c.get("url_hash") and review.get("url_hash")==c["url_hash"]
                and isinstance(review.get("origin_id"),str) and review["origin_id"].strip()):
            return review["origin_id"].strip()
        return None
    primary_origin=origin(main)
    if not primary_origin:
        return dict(main=main["id"],backups=[],state="origin_review_required")
    origins={primary_origin}
    hosts={main["host_key"]}
    backups=[]
    for c in ordered[1:]:
        oid=origin(c)
        if oid and oid not in origins and c["host_key"] not in hosts:
            backups.append(c["id"])
            origins.add(oid)
            hosts.add(c["host_key"])
            if len(backups)==2:
                break
    return dict(main=main["id"],backups=backups,state="reviewed_origin_candidates" if backups else "no_reviewed_independent_backup")
