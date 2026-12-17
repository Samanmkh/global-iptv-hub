"""Bounded movie metadata lookup. Never grants playback or publication rights."""
import json
import os
import re
from datetime import datetime, timezone, timedelta
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen
from playlist_guard import atomic_write
from vod_scope import excluded_vod, film_preference
from vod_year_policy import release_year

ROOT = Path(__file__).resolve().parents[1]
LIMIT = 30

def normalized(title):
    title = re.sub(r"\s*\(\d{4}\)\s*$", "", str(title or ""))
    return " ".join(re.findall(r"\w+", title.casefold()))

def lookup(title, year, key):
    params = urlencode(dict(apikey=key, t=title, y=year, type="movie", r="json"))
    with urlopen("https://www.omdbapi.com/?" + params, timeout=12) as response:
        return json.loads(response.read(1000000))

def evidence(title, year, result):
    if result.get("Response") != "True" or result.get("Type") != "movie":
        return None
    if normalized(title) != normalized(result.get("Title")) or release_year(result.get("Year")) != year:
        return None
    if excluded_vod({"genre":result.get("Genre")}):
        return None
    ident = result.get("imdbID", "")
    if not re.fullmatch(r"tt[0-9]{7,}", ident):
        return None
    try:
        score = float(result["imdbRating"])
    except (ValueError, TypeError, KeyError):
        return None
    row = dict(imdb_id=ident, imdb_rating=score, production_countries=[x.strip() for x in str(result.get("Country","")).split(",") if x.strip()],
               imdb_reference=f"https://www.imdb.com/title/{ident}/", country_reference="https://www.omdbapi.com/",
               title=title, year=year, metadata_provider="OMDb")
    return row if film_preference(row) else None

def refresh(candidates, prior, fetcher, now, limit=LIMIT):
    items = prior.setdefault("items", {})
    eligible = []
    for ident, row in candidates.items():
        year = release_year(row.get("year"), now.year)
        title = row.get("title")
        if not year or not isinstance(title,str) or excluded_vod(row):
            continue
        if "movie" not in str(row.get("kind","")) and not any("movie" in x for x in row.get("discovered_categories",[])):
            continue
        old = items.get(ident,{})
        try:
            if now-datetime.fromisoformat(old["checked_at"]) < timedelta(days=7 if old.get("status")!="error" else 1):
                continue
        except (KeyError, ValueError, TypeError):
            pass
        eligible.append((-year, ident, title))
    eligible.sort()
    for negyear, ident, title in eligible[:limit]:
        try:
            row = evidence(title, -negyear, fetcher(normalized_query(title), -negyear))
            items[ident] = dict(row or {}, status="matched" if row else "unconfirmed_or_outside_scope", checked_at=now.isoformat())
        except (OSError, ValueError, TypeError, KeyError):
            items[ident] = dict(items.get(ident,{}), status="error", checked_at=now.isoformat())
    prior["last_report"] = dict(attempted=min(limit,len(eligible)), matched=sum(x.get("status")=="matched" for x in items.values()))
    return prior

def normalized_query(title):
    return re.sub(r"\s*\(\d{4}\)\s*$", "", title).strip()

def main():
    key = os.environ.get("OMDB_API_KEY")
    if not key:
        print("Film metadata: OMDB_API_KEY not configured; existing metadata preserved")
        return
    path = ROOT/"data/vod_film_metadata.json"
    prior = json.loads(path.read_text()) if path.exists() else {}
    candidates = json.loads((ROOT/"data/vod_discovery.json").read_text())["candidates"]
    result = refresh(candidates, prior, lambda t,y: lookup(t,y,key), datetime.now(timezone.utc))
    atomic_write(path,json.dumps(result,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps(result["last_report"]))

if __name__ == "__main__":
    main()
