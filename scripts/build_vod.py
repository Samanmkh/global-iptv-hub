"""Build separate VOD M3U files from explicitly reviewed direct media entries."""
import json
from vod_scope import film_preference, documentary, animation, excluded_vod
from pathlib import Path
from urllib.parse import urlsplit
ROOT=Path(__file__).resolve().parents[1]

def clean(value):
    return " ".join(str(value).replace('"',"'").split())

def render(rows,kind):
    from vod_year_policy import release_year
    rows=sorted(rows,key=lambda r:(-(release_year(r.get('year')) or 0),str(r.get('series_id') or ''),r.get('season') or 0,r.get('episode') or 0,str(r.get('id') or '')))
    lines=["#EXTM3U"]
    seen=set()
    for r in rows:
        if excluded_vod(r) or r.get("kind")!=kind or r.get("approved") is not True:
            continue
        if kind=="movie" and not film_preference(r):
            continue
        if release_year(r.get("year")) is None or r.get("test_clip") or not r.get("year_reference"):
            continue
        if "duration" in r:
            low,high=(1200,10800) if kind=="serie" else (2400,18000)
            if not isinstance(r["duration"],(float,int)) or not low<=r["duration"]<=high:
                continue
        if not all(r.get(k) for k in ("id","title","rights_basis","source","url")):
            raise ValueError("Incomplete reviewed entry")
        u=urlsplit(r["url"])
        if u.scheme!="https" or not u.hostname or u.username or u.password or u.query or u.fragment or "\n" in r["url"] or "\r" in r["url"]:
            raise ValueError("Only public HTTPS direct media allowed")
        if r["id"] in seen:
            raise ValueError("Duplicate entry id")
        seen.add(r["id"])
        attrs={"tvg-id":r["id"],"tvg-year":release_year(r["year"]),"tvg-type":"movie" if kind=="movie" else "serie","group-title":r.get("group","Open VOD")}
        title=r["title"]
        if kind=="serie":
            if not r.get("series_id") or not r.get("series_title") or not isinstance(r.get("season"),int) or not isinstance(r.get("episode"),int) or min(r["season"],r["episode"])<1:
                raise ValueError("Invalid episode")
            attrs.update({"tvg-serie":r["series_id"],"tvg-season":r["season"],"tvg-episode":r["episode"],"serie-title":title})
            title=f'{r["series_title"]} S{r["season"]:02d}E{r["episode"]:02d}'
        if r.get("poster"):
            attrs["tvg-logo"]=r["poster"]
        lines.extend(['#EXTINF:-1 '+ " ".join(f'{k}="{clean(v)}"' for k,v in attrs.items())+","+clean(title),r["url"]])
    return "\n".join(lines)+"\n"

def main():
    rows=json.loads((ROOT/"data/vod_catalog.json").read_text())["entries"]
    for kind,name in (("movie","movies-test.m3u"),("serie","series-test.m3u")):
        (ROOT/name).write_text(render(rows,kind),encoding="utf-8")
if __name__=="__main__":
    main()
