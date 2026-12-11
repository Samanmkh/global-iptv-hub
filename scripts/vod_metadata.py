"""Inspect archival item metadata; never promote unreviewed files to playback."""
import json
import re
from pathlib import Path
from datetime import datetime, timezone
from urllib.request import urlopen
from playlist_guard import atomic_write
ROOT=Path(__file__).resolve().parents[1]
LIMIT=40

def extract(payload):
    meta=payload.get("metadata",{})
    files=[]
    for f in payload.get("files",[]):
        name=f.get("name","")
        if not isinstance(name,str) or not name.lower().endswith((".mp4",".webm",".mkv")) or f.get("private") in (True,"true","1"):
            continue
        files.append({k:f.get(k) for k in ("name","format","size","length","width","height","source")})
    return dict(title=meta.get("title"),description=str(meta.get("description",""))[:1500],
                license_claim=meta.get("licenseurl"),language=meta.get("language"),
                year=meta.get("year"),files=files[:50],file_count=len(files),approved=False)

def fetch(ident):
    if not re.fullmatch(r"[A-Za-z0-9_.-]{1,160}",ident):
        raise ValueError("Invalid identifier")
    with urlopen("https://archive.org/metadata/"+ident,timeout=12) as r:
        raw=r.read(5_000_001)
    if len(raw)>5_000_000:
        raise ValueError("Oversize metadata")
    return json.loads(raw)

def refresh(candidates,prior,fetcher=fetch,limit=LIMIT):
    items=prior.setdefault("items",{})
    now=datetime.now(timezone.utc)
    def due(key):
        old=items.get(key)
        if not old:
            return True
        return (now-datetime.fromisoformat(old["checked_at"])).total_seconds()>=7*86400
    from vod_review_queue import license_hint
    from vod_year_policy import release_year
    eligible=[k for k in candidates if k.startswith("ia:") and due(k) and release_year(candidates[k].get("year"),now.year) is not None]
    def rank(k):
        return (-release_year(candidates[k]["year"],now.year),not license_hint(candidates[k].get("source_license")),k in items,items.get(k,{}).get("checked_at",""),k)
    # Reserve a quarter for general discovery so missing license metadata is not ignored.
    preferred=sorted(eligible,key=rank)[:max(0,limit*3//4)]
    chosen=set(preferred)
    general=sorted((k for k in eligible if k not in chosen),key=lambda k:(rank(k)[0],not rank(k)[1],*rank(k)[2:]))
    keys=preferred+general[:max(0,limit-len(preferred))]
    ok=0
    for key in keys:
        try:
            result=extract(fetcher(key[3:]))
            result.update(checked_at=now.isoformat(),status="metadata_ok")
            items[key]=result
            ok+=1
        except (OSError,ValueError,TypeError,KeyError) as e:
            old=items.get(key,{})
            items[key]=dict(old,checked_at=now.isoformat(),status="metadata_error",error=type(e).__name__)
    prior["last_report"]=dict(attempted=len(keys),successful=ok,total=len(items),
        with_video_files=sum(bool(r.get("file_count")) for r in items.values()))
    return prior

def main():
    path=ROOT/"data/vod_metadata.json"
    prior=json.loads(path.read_text()) if path.exists() else {}
    candidates=json.loads((ROOT/"data/vod_discovery.json").read_text())["candidates"]
    result=refresh(candidates,prior)
    atomic_write(path,json.dumps(result,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps({"vod_metadata":result["last_report"]}))
if __name__=="__main__":
    main()
