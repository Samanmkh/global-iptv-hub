"""Build a bounded technical review queue from archival metadata, not a public playlist."""
import json
import re
import hashlib
from pathlib import Path
from urllib.parse import quote, urlsplit
from datetime import datetime, timezone, timedelta
from playlist_guard import atomic_write

ROOT=Path(__file__).resolve().parents[1]
LIMIT=10

def license_hint(value):
    # A source claim is evidence for review, not proof of authorization.
    if not isinstance(value,str):
        return False
    p=urlsplit(value.strip())
    return p.scheme in ("https","http") and p.hostname=="creativecommons.org" and bool(re.fullmatch(r"/(?:licenses/by(?:-sa)?/(?:2\.0|2\.5|3\.0|4\.0)|publicdomain/(?:zero|mark)/1\.0)/?",p.path)) and not p.query and not p.fragment

def choose(candidates,items,history,now,limit=LIMIT):
    out=[]
    for key,item in items.items():
        if not re.fullmatch(r"ia:[A-Za-z0-9_.-]{1,160}",key) or item.get("status")!="metadata_ok":
            continue
        if not license_hint(item.get("license_claim")):
            continue
        candidate=candidates.get(key,{})
        if candidate.get("kind")=="series_candidate":
            continue # Episode identities need explicit mapping.
        title=item.get("title") or candidate.get("title")
        if not isinstance(title,str) or not title.strip():
            continue
        files=[]
        for f in item.get("files",[]):
            name=f.get("name")
            if not isinstance(name,str) or not name.lower().endswith(".mp4") or any(x in name for x in ("\\","\r","\n")) or any(x in ("",".","..") for x in name.split("/")):
                continue
            try:
                size=int(f.get("size") or 0)
                height=int(f.get("height") or 0)
            except (ValueError,TypeError):
                continue
            if size<1000000 or size>4000000000:
                continue
            files.append((height,size,name))
        if not files:
            continue
        _,_,name=max(files)
        url="https://archive.org/download/"+quote(key[3:],safe="")+"/"+quote(name,safe="/")
        ident=hashlib.sha256(url.encode()).hexdigest()
        old=history.get(ident,{})
        if old:
            try:
                age=now-datetime.fromisoformat(old["checked_at"])
                if age<timedelta(days=7 if old.get("success") else 2):
                    continue
            except (KeyError,ValueError,TypeError):
                pass
        out.append(dict(id=ident,archive_id=key,title=title[:300],kind="movie",url=url,
                        source=candidate.get("source"),license_claim=item["license_claim"],approved=False))
    out.sort(key=lambda r:(r["id"] in history,history.get(r["id"],{}).get("checked_at",""),r["id"]))
    return out[:max(0,min(limit,LIMIT))]

def main():
    from probe_vod import probe
    import time
    candidates=json.loads((ROOT/"data/vod_discovery.json").read_text())["candidates"]
    items=json.loads((ROOT/"data/vod_metadata.json").read_text())["items"]
    path=ROOT/"data/vod_review_health.json"
    state=json.loads(path.read_text()) if path.exists() else {"history":{}}
    history=state["history"]
    now=datetime.now(timezone.utc)
    queue=choose(candidates,items,history,now)
    passed=0
    for row in queue:
        result=probe(row)
        passed+=bool(result.get("success"))
        history[row["id"]]=dict(candidate=row,checked_at=datetime.now(timezone.utc).isoformat(),**result)
        time.sleep(3)
    state["last_report"]=dict(tested=len(queue),passed=passed,total=len(history),published=0)
    atomic_write(path,json.dumps(state,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps({"vod_review":state["last_report"]}))

if __name__=="__main__":
    main()
