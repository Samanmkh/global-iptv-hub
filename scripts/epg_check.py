"""Inspect XMLTV sources without publishing programme content or guessing IDs."""
import datetime as dt
import json
import re
import xml.etree.ElementTree as ET
from collections import Counter
from collect_channels import fetch
from validate_sources import ROOT

def timestamp(value):
    if not isinstance(value,str) or not re.fullmatch(r"\d{14} [+-]\d{4}",value):
        return None
    try:
        return dt.datetime.strptime(value,"%Y%m%d%H%M%S %z")
    except ValueError:
        return None

def inspect_guide(text, now=None):
    now=now or dt.datetime.now(dt.timezone.utc)
    if "<!DOCTYPE" in text.upper() or "<!ENTITY" in text.upper():
        raise ValueError("unsafe XML declarations")
    root=ET.fromstring(text)
    if root.tag!="tv":
        raise ValueError("not XMLTV")
    ids=Counter(c.get("id") for c in root.findall("channel") if c.get("id"))
    active=set()
    future=set()
    valid=invalid=0
    for p in root.findall("programme"):
        cid=p.get("channel")
        start,stop=timestamp(p.get("start")),timestamp(p.get("stop"))
        if cid not in ids or not start or not stop or stop<=start:
            invalid+=1
            continue
        valid+=1
        if start<=now<stop:
            active.add(cid)
        if now<=start<now+dt.timedelta(hours=48):
            future.add(cid)
    return dict(channel_ids=sorted(k for k,v in ids.items() if v==1),
        duplicate_ids=sum(v>1 for v in ids.values()),valid_programmes=valid,
        invalid_programmes=invalid,active_channels=len(active),
        upcoming_channels=len(future),fresh_ids=sorted((active|future)&{k for k,v in ids.items() if v==1}))

def main():
    registry=json.loads((ROOT/"config/sources.yml").read_text())
    inv=json.loads((ROOT/"reports/channel_inventory.json").read_text())
    canonical={r["channel_id"] for r in inv if r.get("channel_id")}
    results=[]
    for source in registry["sources"]:
        if source["kind"]!="epg":
            continue
        try:
            _,body=fetch(source)
            guide=inspect_guide(body)
            ids=set(guide.pop("channel_ids"))
            fresh=set(guide.pop("fresh_ids"))
            results.append(dict(source_id=source["id"],status="ok",channels=len(ids),
                exact_id_matches=len(ids&canonical),fresh_exact_matches=len(fresh&canonical),**guide))
        except Exception as exc:
            results.append(dict(source_id=source["id"],status="error",error=type(exc).__name__))
    report=dict(checked_at=dt.datetime.now(dt.timezone.utc).isoformat(),sources=results,published=False)
    (ROOT/"reports/epg_coverage.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report))
if __name__=="__main__":
    main()
