"""Match an authorized provider's locally exported VOD catalog to movie targets.
Read local JSON only; never transmit or print credentials, URLs, or stream IDs.
Usage: python scripts/match_provider_vod.py provider_movies.json
"""
import argparse
import json
import re
from pathlib import Path
from vod_film_metadata import normalized
from vod_scope import film_preference

ROOT=Path(__file__).resolve().parents[1]

def match(rows, metadata):
    index={}
    for row in metadata.values():
        if row.get("status")=="matched" and film_preference(row):
            index.setdefault((normalized(row["title"]),row["year"]),{})[row["imdb_id"]]=row
    found={}
    for row in rows:
        if not isinstance(row,dict):
            continue
        name=row.get("name") or row.get("title")
        if not isinstance(name,str):
            continue
        # Exact title/year only; ambiguous labels require separate review.
        m=re.fullmatch(r"(.*?)\s*\((20\d{2})\)\s*",name)
        if m:
            title,year=m.group(1),int(m.group(2))
        else:
            title=name
            try: year=int(row.get("year"))
            except (ValueError,TypeError): continue
        candidates=index.get((normalized(title),year),{})
        if len(candidates)!=1:
            continue
        ident,film=next(iter(candidates.items()))
        found[ident]=dict(title=film["title"],year=year,imdb_id=ident,rating=film["imdb_rating"],status="provider_catalog_match_only")
    return sorted(found.values(),key=lambda x:(-x["year"],x["title"]))

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("catalog",type=Path)
    args=parser.parse_args()
    rows=json.loads(args.catalog.read_text(encoding="utf-8-sig"))
    if not isinstance(rows,list):
        raise ValueError("Expected a JSON array of provider movie entries")
    metadata=json.loads((ROOT/"data/vod_film_metadata.json").read_text())["items"]
    result=match(rows,metadata)
    print(json.dumps({"matches":len(result),"movies":result},ensure_ascii=False,indent=2))

if __name__=="__main__":
    main()
