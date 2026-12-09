"""Discover technical candidates from explicitly reviewed broadcaster host rules.

No discovered URL is published or written to an artifact. Host rules require
review; an empty rule set deliberately admits no new URLs.
"""
import hashlib
from urllib.parse import urlsplit

def candidate(row, meta, rule):
    url=row.get("url","")
    try:
        p=urlsplit(url)
        if p.scheme!="https" or p.username or p.password or p.query or p.fragment or p.port not in (None,443):
            return None
        if p.hostname!=rule["host"] or not p.path.startswith(rule["path_prefix"]) or not p.path.endswith(".m3u8"):
            return None
        if not rule.get("review_evidence") or rule.get("channel_id")!=meta.get("channel_id"):
            return None
        if rule.get("technical_probe_allowed") is not True or rule.get("unencrypted") is not True:
            return None
    except (ValueError,TypeError):
        return None
    return dict(id="discovered-"+hashlib.sha256(url.encode()).hexdigest(),url=url,
        channel_id=meta["channel_id"],priority=meta.get("priority","P3"),
        status="test_only",public_access=True,unencrypted=True,
        review_evidence=rule["review_evidence"])

def select(records, rules, existing, limit=100):
    seen={r["url"] for r in existing}
    out=[]
    by_channel={}
    for rule in rules:
        by_channel.setdefault(rule.get("channel_id"),[]).append(rule)
    for row,meta in records:
        for rule in by_channel.get(meta.get("channel_id"),[]):
            c=candidate(row,meta,rule)
            if c and c["url"] not in seen:
                seen.add(c["url"])
                out.append(c)
    out.sort(key=lambda r:(r["priority"],r["id"]))
    return out[:limit]
