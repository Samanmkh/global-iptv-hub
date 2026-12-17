"""Discover archival video metadata via Internet Archive.
Labels are source claims; candidates never become published entries automatically.
"""
import json
from vod_scope import documentary
import re
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen
from datetime import datetime, timezone
from playlist_guard import atomic_write

ROOT=Path(__file__).resolve().parents[1]
API="https://archive.org/advancedsearch.php"
def parse_items(docs, category='movie_candidate'):
    result={}
    for d in docs:
        ident=d.get("identifier")
        if not isinstance(ident,str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,160}",ident):
            continue
        if documentary(d, {"kind":category}):
            continue
        title=d.get("title")
        if not isinstance(title,str) or not title.strip():
            continue
        result["ia:"+ident]=dict(id="ia:"+ident,title=title[:300],source="https://archive.org/details/"+ident,
            kind=category,source_license=d.get("licenseurl"),approved=False,
            year=d.get("year"),language=d.get("language"))
    return result
QUERIES={
    "continuing_series_candidate":'mediatype:movies AND licenseurl:[* TO *] AND (title:"Amour Océan" OR title:"Amour Ocean" OR title:"Heat Guy J" OR title:"Hilda Season" OR title:"Hilda Episode") AND NOT title:(trailer OR teaser OR clip OR compilation)',
    "fiction_movie_candidate":'mediatype:movies AND licenseurl:[* TO *] AND (subject:"feature film" OR title:"full length movie" OR subject:"independent cinema" OR subject:"narrative film") AND (subject:drama OR subject:comedy OR subject:thriller OR subject:horror OR subject:romance OR subject:fiction) AND NOT title:(trailer OR clips OR short OR compilation)',
    "independent_movie_candidate":'mediatype:movies AND licenseurl:[* TO *] AND (title:"feature film" OR subject:"independent film" OR subject:"indie film") AND NOT title:(short OR trailer OR clips OR teaser)',
    "web_series_candidate":'mediatype:movies AND licenseurl:[* TO *] AND (subject:"web series" OR subject:webseries) AND NOT title:(short OR trailer OR clips OR teaser)',
    "long_movie_candidate":'mediatype:movies AND licenseurl:[* TO *] AND (subject:"feature film" OR subject:"full movie" OR subject:"feature length") AND NOT title:(trailer OR teaser OR clip OR short)',
    "long_series_candidate":'mediatype:movies AND licenseurl:[* TO *] AND (title:episode OR title:season OR subject:"television series") AND NOT title:(trailer OR teaser OR clip OR short)',
    "movie_candidate":"mediatype:movies AND collection:feature_films",
    "series_candidate":"mediatype:movies AND collection:classic_tv",
    "animation_candidate":"mediatype:movies AND collection:animationandcartoons",
    "open_series_candidate":'mediatype:movies AND collection:classic_tv AND licenseurl:[* TO *]',
    "open_movie_candidate":'mediatype:movies AND collection:feature_films AND licenseurl:[* TO *]',
    "open_animation_candidate":'mediatype:movies AND collection:animationandcartoons AND licenseurl:[* TO *]',
}
PAGE_SIZE=100

def fetch_page(query,page,sort):
    params=[("q",query),("rows",str(PAGE_SIZE)),("page",str(page)),("sort[]",sort),("output","json")]
    params += [("fl[]",x) for x in ("identifier","title","year","language","licenseurl","subject","collection")]
    with urlopen(API+"?"+urlencode(params),timeout=25) as response:
        body=response.read(4_000_001)
        if len(body)>4_000_000:
            raise ValueError("Response too large")
    document=json.loads(body)
    if "response" not in document:
        raise ValueError("Archive search returned no response object")
    payload=document["response"]
    return payload["docs"],int(payload["numFound"])

def next_page(page,total):
    return page+1 if page*PAGE_SIZE<total else 1

def refresh(prior,fetch=fetch_page):
    old=prior.setdefault("candidates",{})
    cursors=prior.setdefault("pages",{})
    report={}
    from vod_year_policy import release_year
    current=min(2026,datetime.now(timezone.utc).year)
    initial=len(old)
    successes=0
    for category,query in QUERIES.items():
        page=max(1,int(cursors.get("year_v2:"+category,1)))
        query+=f" AND year:[2000 TO {current}] AND NOT collection:documentary_films AND NOT title:(documentary OR documentaries OR docuseries)"
        summary={"backfill_page":page,"requests_ok":0,"seen":0,"errors":[]}
        matched=set()
        for mode,p,sort in (("recent",1,"year desc"),("backfill",page,"year desc")):
            try:
                docs,total=fetch(query,p,sort)
                items=parse_items(docs,category)
                for ident,item in items.items():
                    if release_year(item.get("year"),current) is None:
                        continue
                    previous=old.get(ident,{})
                    item["discovered_categories"]=sorted(set(previous.get("discovered_categories",[]))|{category})
                    old[ident]=item
                matched.update(items)
                summary[mode+"_total"]=total
                summary[mode+"_returned"]=len(docs)
                summary["requests_ok"]+=1
                successes+=1
                if mode=="backfill":
                    cursors["year_v2:"+category]=next_page(page,total)
            except (OSError,ValueError,KeyError,TypeError) as exc:
                summary["errors"].append({"mode":mode,"type":type(exc).__name__})
        summary["seen"]=len(matched)
        report[category]=summary
    if not successes:
        raise RuntimeError("All archive metadata requests failed; previous catalog preserved")
    prior.update(last_success=datetime.now(timezone.utc).isoformat(),last_new=len(old)-initial,
                 last_report=report,partial=successes<2*len(QUERIES))
    return prior

def main():
    path=ROOT/"data/vod_discovery.json"
    prior=json.loads(path.read_text()) if path.exists() else {"candidates":{}}
    result=refresh(prior)
    atomic_write(path,json.dumps(result,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps({"vod_discovery":{"new":result["last_new"],"total":len(result["candidates"]),
         "partial":result["partial"],"categories":result["last_report"]}}))
if __name__=="__main__":
    main()
