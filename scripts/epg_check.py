"""Inspect XMLTV sources without publishing programme content or guessing IDs."""
import datetime as dt
import json
import re
import xml.etree.ElementTree as ET
from collections import Counter
from collect_channels import fetch, parse_m3u, digest
from epg_matching import propose
from collections import defaultdict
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
    names={c.get('id'):[n.text or '' for n in c.findall('display-name')] for c in root.findall('channel') if c.get('id') and ids[c.get('id')]==1}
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
    return dict(channel_names=names,channel_ids=sorted(k for k,v in ids.items() if v==1),
        duplicate_ids=sum(v>1 for v in ids.values()),valid_programmes=valid,
        invalid_programmes=invalid,active_channels=len(active),
        upcoming_channels=len(future),fresh_ids=sorted((active|future)&{k for k,v in ids.items() if v==1}))

def main():
    registry=json.loads((ROOT/"config/sources.yml").read_text())
    inv=json.loads((ROOT/"reports/channel_inventory.json").read_text())
    canonical={r["channel_id"] for r in inv if r.get("channel_id")}
    results=[]
    candidates=[]
    sources={r['id']:r for r in registry['sources']}
    by_hash=defaultdict(set)
    for r in inv:
        if r.get('channel_id'):
            for h in r.get('streams',{}):
                by_hash[h].add((r['channel_id'],r.get('feed_id') or ''))
    for source in registry["sources"]:
        if source["kind"]!="epg":
            continue
        try:
            _,body=fetch(source)
            guide=inspect_guide(body)
            names=guide.pop('channel_names')
            ids=set(guide.pop("channel_ids"))
            fresh=set(guide.pop("fresh_ids"))
            links=defaultdict(set)
            link_status="not_configured"
            related=sources.get(source.get("related_to"))
            if related and related["kind"]=="m3u":
                try:
                    _,playlist=fetch(related)
                    for r in parse_m3u(playlist):
                        if r.get("channel") in ids:
                            links[r["channel"]].update(by_hash.get(digest(r["url"]),set()))
                    link_status="ok"
                except Exception:
                    link_status="error"
            matches=propose(names,fresh,inv,links)
            candidates.extend(dict(m,source_id=source["id"]) for m in matches)
            results.append(dict(source_id=source["id"],status="ok",channels=len(ids),
                source_link_status=link_status,proposed_mappings=len(matches),
                fresh_proposed_mappings=sum(m["fresh"] for m in matches),
                exact_id_matches=len(ids&canonical),fresh_exact_matches=len(fresh&canonical),**guide))
        except Exception as exc:
            results.append(dict(source_id=source["id"],status="error",error=type(exc).__name__))
    report=dict(checked_at=dt.datetime.now(dt.timezone.utc).isoformat(),sources=results,published=False)
    (ROOT/"reports/epg_coverage.json").write_text(json.dumps(report,indent=2)+"\n")
    (ROOT/'reports/epg_mapping_candidates.json').write_text(json.dumps(candidates,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(report))
if __name__=="__main__":
    main()
