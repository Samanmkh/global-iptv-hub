"""Independent bounded episode metadata; no stream lookup or publication approval."""
import json
import os
import re
from datetime import datetime, timezone, timedelta
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from episode_identity import episode_hint, label
from playlist_guard import atomic_write
from vod_film_metadata import normalized
from vod_scope import excluded_vod, non_fiction_program, verified_fiction
from vod_year_policy import release_year

ROOT=Path(__file__).resolve().parents[1]
LIMIT=10
SERIES_KINDS={"continuing_series_candidate","series_candidate","open_series_candidate","long_series_candidate","web_series_candidate"}

def target(candidate, item, now):
    if item.get("status")!="metadata_ok" or excluded_vod(candidate,item) or non_fiction_program(item):
        return None
    if not SERIES_KINDS.intersection([candidate.get("kind"),*candidate.get("discovered_categories",[])]):
        return None
    title=item.get("title")
    if not isinstance(title,str):
        return None
    hint=episode_hint(title)
    parsed=label(title)
    year=release_year(item.get("year"),now.year)
    if not hint or not parsed or not parsed[0] or not year:
        return None
    if (parsed[1],parsed[2])!=(hint["season"],hint["episode"]):
        return None
    return dict(show=parsed[0],year=year,**hint)

def evidence(query, series, episode, now):
    if series.get("Response")!="True" or series.get("Type")!="series" or normalized(series.get("Title"))!=query["show"]:
        return None
    sid=series.get("imdbID","")
    eid=episode.get("imdbID","")
    if not all(isinstance(x,str) and re.fullmatch(r"tt[0-9]{7,}",x) for x in (sid,eid)) or sid==eid:
        return None
    if episode.get("Response")!="True" or episode.get("Type")!="episode" or episode.get("seriesID")!=sid:
        return None
    if str(episode.get("Season"))!=str(query["season"]) or str(episode.get("Episode"))!=str(query["episode"]):
        return None
    try:
        airdate=datetime.strptime(episode["Released"],"%d %b %Y").date()
    except (ValueError,TypeError,KeyError):
        return None
    if airdate.year!=query["year"] or airdate>now.date():
        return None
    if not episode.get("Title") or episode["Title"]=="N/A":
        return None
    row=dict(**query,series_id=sid,series_title=series["Title"],episode_id=eid,episode_title=episode["Title"],
             airdate=airdate.isoformat(),genre=series.get("Genre"),genre_reference=f"https://www.imdb.com/title/{sid}/",
             identity_reference=f"https://www.imdb.com/title/{eid}/")
    if excluded_vod(row,{"genre":episode.get("Genre")}) or not verified_fiction(row):
        return None
    return row

def refresh(candidates,items,prior,fetcher,now,limit=LIMIT):
    saved=prior.setdefault("items",{})
    due=[]
    eligible=0
    cooldown=0
    for key,item in items.items():
        query=target(candidates.get(key,{}),item,now)
        if not query:
            continue
        eligible+=1
        old=saved.get(key,{})
        try:
            if old.get("query")==query and timedelta(0)<=now-datetime.fromisoformat(old["checked_at"])<timedelta(days=1 if old.get("status")=="error" else 7):
                cooldown+=1
                continue
        except (KeyError,ValueError,TypeError):
            pass
        due.append((-query["year"],key,query))
    batch=sorted(due)[:max(0,min(limit,LIMIT))]
    for _,key,query in batch:
        try:
            series=fetcher(t=query["show"],type="series")
            sid=series.get("imdbID","")
            episode=fetcher(i=sid,Season=query["season"],Episode=query["episode"]) if isinstance(sid,str) and re.fullmatch(r"tt[0-9]{7,}",sid) else {}
            row=evidence(query,series,episode,now)
            saved[key]=dict(row or {},query=query,status="matched" if row else "unconfirmed",checked_at=now.isoformat())
        except (OSError,ValueError,TypeError,KeyError):
            saved[key]=dict(query=query,status="error",checked_at=now.isoformat())
    prior["last_report"]=dict(eligible=eligible,cooldown=cooldown,due=len(due),
        attempted=len(batch),remaining_due=len(due)-len(batch),
        matched=sum(r.get("status")=="matched" for r in saved.values()),
        unconfirmed=sum(r.get("status")=="unconfirmed" for r in saved.values()),
        errors=sum(r.get("status")=="error" for r in saved.values()))
    return prior

def main():
    key=os.environ.get("OMDB_API_KEY","").strip()
    if not key:
        print("Series metadata: OMDB_API_KEY not configured; existing cache preserved")
        return
    def fetcher(**params):
        url="https://www.omdbapi.com/?"+urlencode(dict(params,apikey=key,r="json"))
        with urlopen(Request(url,headers={"User-Agent":"Global-IPTV-Hub/1.0","Accept":"application/json"}),timeout=12) as response:
            return json.loads(response.read(1000000))
    path=ROOT/"data/vod_series_metadata.json"
    prior=json.loads(path.read_text()) if path.exists() else {}
    candidates=json.loads((ROOT/"data/vod_discovery.json").read_text())["candidates"]
    items=json.loads((ROOT/"data/vod_metadata.json").read_text())["items"]
    result=refresh(candidates,items,prior,fetcher,datetime.now(timezone.utc))
    atomic_write(path,json.dumps(result,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps({"series_metadata":result["last_report"]}))

if __name__=="__main__":
    main()
