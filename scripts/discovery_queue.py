"""Discover technical candidates from explicitly reviewed broadcaster host rules.

No discovered URL is published or written to an artifact. Explicit host rules are optional in automatic technical screening mode.
"""
import hashlib
from urllib.parse import parse_qsl, unquote, urlsplit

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

def public_candidate(row, meta, *, reviewed_media=False):
    """Screen public listing candidates for technical testing, not publication."""
    import ipaddress
    import re
    url=row.get("url","")
    try:
        p=urlsplit(url)
        host=p.hostname or ""
        standard_ports = {"https": 443, "http": 80}
        allowed_schemes = standard_ports if reviewed_media else {"https"}
        if p.scheme not in allowed_schemes or p.username or p.password or p.fragment:
            return None
        if p.port not in (None, standard_ports[p.scheme]):
            return None
        if p.query and (not reviewed_media or not all(
            key in {"quality", "resolution", "format", "variant"} and re.fullmatch(r"[\w.-]{1,32}", value, re.ASCII)
            for key, value in parse_qsl(p.query, strict_parsing=True, max_num_fields=4)
        )):
            return None
        if "." not in host or host.endswith((".local",".internal",".localhost")):
            return None
        try:
            ipaddress.ip_address(host)
            return None
        except ValueError:
            pass
        if not re.fullmatch(r"[a-zA-Z0-9.-]+",host) or (not reviewed_media and not p.path.lower().endswith(".m3u8")):
            return None
        if re.search(r"(?i)(?:password|token|secret|/get\.php|/live/[^/]+/[^/]+/[^/]+\.ts)",unquote(p.path)) or any(char.isspace() for char in url):
            return None
    except (ValueError,TypeError):
        return None
    return dict(id="discovered-"+hashlib.sha256(url.encode()).hexdigest(),url=url,
        channel_id=meta.get("channel_id") or None,priority=meta.get("priority","P3"),
        identity_status="metadata_only" if meta.get("channel_id") else "unidentified",
        status="test_only",public_access=True,unencrypted=True,
        review_evidence="Public listing candidate; access and encryption not independently verified; technical test only")

def select(records, rules, existing, limit=100, automatic=False):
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
    if automatic:
        # Prefer a resolved identity when the same URL appears in both pools.
        for row,meta in sorted(records,key=lambda pair:not bool(pair[1].get("channel_id"))):
            c=public_candidate(row,meta)
            if c and c["url"] not in seen:
                seen.add(c["url"])
                out.append(c)
    out.sort(key=lambda r:(r["priority"],r["id"]))
    return out if limit is None else out[:limit]
