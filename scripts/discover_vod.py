"""Discover public-domain-labelled film candidates via Internet Archive.
Labels are source claims; candidates never become published entries automatically.
"""
import json
import re
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen
from datetime import datetime, timezone
from playlist_guard import atomic_write

ROOT=Path(__file__).resolve().parents[1]
API="https://archive.org/advancedsearch.php"
def parse_items(docs):
    result={}
    for d in docs:
        ident=d.get("identifier")
        if not isinstance(ident,str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,160}",ident):
            continue
        title=d.get("title")
        if not isinstance(title,str) or not title.strip():
            continue
        result["ia:"+ident]=dict(id="ia:"+ident,title=title[:300],source="https://archive.org/details/"+ident,
            kind="movie_candidate",source_license=d.get("licenseurl"),approved=False,
            year=d.get("year"),language=d.get("language"))
    return result
def main():
    path=ROOT/"data/vod_discovery.json"
    prior=json.loads(path.read_text()) if path.exists() else {"candidates":{}}
    params=[("q",'mediatype:movies AND collection:feature_films AND (licenseurl:"*publicdomain*" OR licenseurl:"*creativecommons.org/licenses/by/*")'),
            ("rows","100"),("page","1"),("sort[]","publicdate desc"),("output","json")]
    params += [("fl[]",x) for x in ("identifier","title","year","language","licenseurl")]
    with urlopen(API+"?"+urlencode(params),timeout=35) as response:
        body=response.read(4_000_001)
        if len(body)>4_000_000:
            raise ValueError("Response too large")
    docs=json.loads(body)["response"]["docs"]
    found=parse_items(docs)
    old=prior["candidates"]
    added=len(set(found)-set(old))
    old.update(found)
    prior.update(last_success=datetime.now(timezone.utc).isoformat(),last_new=added,last_seen=len(found))
    atomic_write(path,json.dumps(prior,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps({"vod_discovery":{"new":added,"total":len(old),"seen":len(found)}}))
if __name__=="__main__":
    main()
