"""Measure recent-release programming from explicit XMLTV release dates only."""
from collections import defaultdict
import datetime as dt
import re
import xml.etree.ElementTree as ET

def extract(body,mappings,media_ids,now,parse_timestamp):
    if "<!DOCTYPE" in body.upper() or "<!ENTITY" in body.upper():
        raise ValueError("unsafe XML declarations")
    mapped={m["epg_id"]:m for m in mappings if m.get("fresh") and m["channel_id"] in media_ids and m.get("method") in ("exact_id","source_id_and_exact_name")}
    rows=[]
    for p in ET.fromstring(body).findall("programme"):
        m=mapped.get(p.get("channel"))
        start,stop=parse_timestamp(p.get("start")),parse_timestamp(p.get("stop"))
        if not m or not start or not stop or stop<=start or stop<=now or start>=now+dt.timedelta(hours=48):
            continue
        dates={x.text.strip() for x in p.findall("date") if x.text and re.fullmatch(r"[0-9]{4}",x.text.strip())}
        year=int(next(iter(dates))) if len(dates)==1 else None
        if year is not None and not 1888<=year<=now.year:
            year=None
        rows.append((m["channel_id"],m.get("feed_id") or "",start.isoformat(),year))
        if len(rows)>=3000:
            break
    return rows

def summarize(rows,year):
    slots=defaultdict(set)
    for channel,feed,start,release in rows:
        slots[(channel,feed,start)].add(release)
    groups=defaultdict(list)
    for (channel,feed,start),values in slots.items():
        known=values-{None}
        groups[(channel,feed)].append(next(iter(known)) if len(known)==1 else None)
    result=[]
    for (channel,feed),years in sorted(groups.items()):
        known=[v for v in years if v is not None]
        recent=sum(v>=year-2 for v in known)
        result.append(dict(channel_id=channel,feed_id=feed,programmes=len(years),dated=len(known),recent=recent,
            recent_share=round(recent/len(known),3) if known else None,
            status="recent_schedule_candidate" if len(known)>=5 and len(known)/len(years)>=0.5 and recent/len(known)>=0.5 else "insufficient_or_mixed_evidence",
            playback_verified=False))
    return result

def eligible_media_ids(inventory):
    """Exclude all Iranian/Persian and unknown-language feeds from recency preference."""
    def protected(row):
        langs={str(x).casefold() for x in row.get("languages") or []}
        return (str(row.get("country") or "").upper()=="IR" or row.get("priority")=="P0"
                or bool(langs & {"fas","pes","per","fa","prs","tgk","dar","farsi","persian"})
                or not langs or langs <= {"und","unknown"})
    excluded={r["channel_id"] for r in inventory if r.get("channel_id") and protected(r)}
    return {r["channel_id"] for r in inventory if r.get("channel_id") and r["channel_id"] not in excluded
            and set(r.get("categories") or []) & {"movies","series","film","cinema"}}

def fresh_preferences(document,now):
    try:
        checked=dt.datetime.fromisoformat(document["checked_at"])
        age=(now-checked).total_seconds()
        if not 0<=age<=24*3600:
            return set()
        return {(r["channel_id"],r.get("feed_id") or "") for r in document["channels"]
                if r.get("status")=="recent_schedule_candidate"}
    except (KeyError,ValueError,TypeError,AttributeError):
        return set()
