"""Inspect archival item metadata; never promote unreviewed files to playback."""
import json
from vod_scope import documentary, animation, excluded_vod, non_fiction_program
import re
from pathlib import Path
from datetime import datetime, timezone
from urllib.request import urlopen
from playlist_guard import atomic_write
ROOT=Path(__file__).resolve().parents[1]
LIMIT=40

def item_year(meta, indexed_year):
    """Use the item's date only when it agrees with the catalog year. Never use upload dates."""
    from vod_year_policy import release_year
    year=meta.get("year")
    raw=meta.get("date")
    if not isinstance(raw,str) or not re.fullmatch(r"[0-9]{4}(?:-[0-9]{2}(?:-[0-9]{2})?)?",raw):
        return year,"year" if year is not None else "missing"
    try:
        parsed=datetime.strptime(raw, {4:"%Y",7:"%Y-%m",10:"%Y-%m-%d"}[len(raw)]).year
    except ValueError:
        return year,"year" if year is not None else "missing"
    if year is not None:
        if release_year(year)!=parsed:
            return None,"conflict"
        return year,"year"
    if release_year(indexed_year)==parsed:
        return parsed,"date_and_index"
    return None,"unconfirmed"


def extract(payload,indexed_year=None):
    meta=payload.get("metadata",{})
    year,basis=item_year(meta,indexed_year)
    files=[]
    for f in payload.get("files",[]):
        name=f.get("name","")
        if not isinstance(name,str) or not name.lower().endswith((".mp4",".webm",".mkv")) or f.get("private") in (True,"true","1"):
            continue
        files.append({k:f.get(k) for k in ("name","format","size","length","width","height","source")})
    return dict(is_documentary=documentary(meta),is_animation=animation(meta),title=meta.get("title"),description=str(meta.get("description",""))[:1500],
                license_claim=meta.get("licenseurl"),language=meta.get("language"),
                year=year,year_basis=basis,files=files[:50],file_count=len(files),approved=False)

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
        interval=6*3600 if old.get("transient_timeout") else 7*86400
        return (now-datetime.fromisoformat(old["checked_at"])).total_seconds()>=interval
    from vod_review_queue import license_hint, compilation_hint, title_year_conflict
    from vod_year_policy import release_year
    eligible=[k for k in candidates if k.startswith("ia:") and due(k) and not non_fiction_program(candidates[k]) and not excluded_vod(candidates[k],items.get(k)) and not compilation_hint(candidates[k].get("title"),k)
              and not title_year_conflict(str(candidates[k].get("title") or ""),release_year(candidates[k].get("year")))
              and release_year(candidates[k].get("year"),min(now.year,2026)) is not None]
    def rank(k):
        return (-release_year(candidates[k]["year"],now.year),not license_hint(candidates[k].get("source_license")),"continuing_series_candidate" not in candidates[k].get("discovered_categories",[]),not bool({"long_movie_candidate","long_series_candidate","fiction_movie_candidate","independent_movie_candidate","web_series_candidate"} & set(candidates[k].get("discovered_categories",[]))),k in items,items.get(k,{}).get("checked_at",""),k)
    def format_group(key):
        entry=candidates[key]
        tags=set(entry.get("discovered_categories",[]))|{entry.get("kind")}
        if tags & {"continuing_series_candidate","long_series_candidate","web_series_candidate","open_series_candidate","series_candidate"}:
            return "series"
        if tags & {"movie_candidate","open_movie_candidate","fiction_movie_candidate","independent_movie_candidate","long_movie_candidate"}:
            return "movie"
        return "other"
    def balanced(pool, count):
        selected=[]
        for fmt in ("movie","series"):
            selected.extend([k for k in pool if format_group(k)==fmt][:count//2])
        used=set(selected)
        selected.extend([k for k in pool if k not in used][:count-len(selected)])
        return selected

    # Reserve general discovery slots only among candidates from the same year.
    keys=[]
    for year in sorted({rank(k)[0] for k in eligible}):
        room=limit-len(keys)
        if room<=0:
            break
        pool=sorted((k for k in eligible if rank(k)[0]==year),key=rank)
        preferred=balanced([k for k in pool if not rank(k)[1]],room-room//4)
        picked=set(preferred)
        rest=sorted((k for k in pool if k not in picked),key=lambda k:not rank(k)[1])
        keys.extend(preferred+rest[:room-len(preferred)])
    # Keep the newest independent movie lane moving when a newer series
    # fills all remaining seats. Only replace surplus series slots.
    needed=max(0,limit//4-sum(format_group(k)=="movie" for k in keys))
    if needed:
        movies=sorted((k for k in eligible if k not in keys and format_group(k)=="movie"
                       and license_hint(candidates[k].get("source_license"))),key=rank)
        replace=[i for i,k in enumerate(keys) if format_group(k)=="series"][limit//2:]
        for i,k in zip(reversed(replace),movies[:needed]):
            keys[i]=k
        keys.sort(key=rank)
    ok=0
    for key in keys:
        try:
            result=extract(fetcher(key[3:]),candidates[key].get("year"))
            result.update(checked_at=now.isoformat(),status="metadata_ok")
            items[key]=result
            ok+=1
        except (OSError,ValueError,TypeError,KeyError) as e:
            old=items.get(key,{})
            items[key]=dict(old,checked_at=now.isoformat(),status="metadata_error",error=type(e).__name__,
                            transient_timeout=isinstance(getattr(e,"reason",e),TimeoutError))
    prior["last_report"]=dict(attempted=len(keys),successful=ok,total=len(items),
        date_and_index=sum(items[k].get("year_basis")=="date_and_index" for k in keys),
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
