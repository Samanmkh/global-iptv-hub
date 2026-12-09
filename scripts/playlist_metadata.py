"""Conservative metadata matching. Never infer EPG identity from channel names."""
from urllib.parse import urlsplit
from collections import defaultdict

def public_metadata_url(value):
    if not isinstance(value,str) or any(ord(c)<33 or c=='"' for c in value):
        return False
    try:
        p=urlsplit(value)
        return p.scheme=="https" and bool(p.hostname) and not p.username and not p.password and not p.query and not p.fragment and p.port in (None,443)
    except ValueError:
        return False

def logo_index(rows):
    out=defaultdict(set)
    for r in rows:
        if isinstance(r,dict) and r.get("channel") and public_metadata_url(r.get("url")):
            out[(r["channel"],r.get("feed") or "")].add(r["url"])
    return {key:sorted(values) for key,values in out.items()}

def enrich_metadata(row, inventory, logos, mappings):
    result=dict(row)
    key=(row["channel_id"],row.get("feed_id") or "")
    meta=inventory.get(key,{})
    for field in ("country","languages","categories","network","football_candidate"):
        if not result.get(field) and meta.get(field):
            result[field]=meta[field]
    mapping=mappings.get(key,{})
    # Candidate logos from metadata are reported, not automatically published.
    options=logos.get(key,[]) or (logos.get((key[0],""),[]) if key[1] else [])
    result["logo_candidates"]=len(options)
    if mapping.get("approved") is True and mapping.get("evidence"):
        if public_metadata_url(mapping.get("logo_url")):
            result["logo_url"]=mapping["logo_url"]
        if mapping.get("epg_id") and public_metadata_url(mapping.get("epg_url")):
            result["epg_id"]=mapping["epg_id"]
            result["epg_url"]=mapping["epg_url"]
    return result
