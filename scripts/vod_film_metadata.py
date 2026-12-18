"""Bounded movie metadata lookup. Never grants playback or publication rights."""
import json
import os
import re
from datetime import datetime, timezone, timedelta
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen, Request
from urllib.error import HTTPError
from playlist_guard import atomic_write
from vod_scope import excluded_vod, film_preference, verified_fiction
from vod_year_policy import release_year

ROOT = Path(__file__).resolve().parents[1]
LIMIT = 30
# Metadata-only starting points; never treated as playable files or licenses.
SEEDS = {2025: ["Sinners", "Hamnet", "One Battle After Another", "F1", "Weapons", "Train Dreams"], 2024: ["Dune: Part Two", "The Brutalist", "Conclave", "Anora", "Sing Sing", "A Real Pain", "The Substance"], 2023: ["Oppenheimer", "The Holdovers", "Past Lives", "Poor Things"], 2022: ["Top Gun: Maverick", "The Banshees of Inisherin", "Aftersun"], 2021: ["Dune", "The Last Duel", "The Power of the Dog"], 2020: ["The Father", "Sound of Metal"]}

def catalog_targets(now, fetcher, prior):
    """Rotate release years using public film metadata, never video links."""
    years = list(range(now.year, 2019, -1))
    cursor = int(prior.get("catalog_cursor", 0)) % len(years)
    year = years[cursor]
    offsets = prior.setdefault("catalog_offsets", {})
    offset = int(offsets.get(str(year), 0))
    query = ("SELECT DISTINCT ?film ?filmLabel ?imdb WHERE { "
             "?film wdt:P31 wd:Q11424; wdt:P577 ?date; wdt:P345 ?imdb. "
             "{ ?film wdt:P495 ?country. VALUES ?country { wd:Q30 wd:Q145 } } UNION { ?film wdt:P364 wd:Q1860. } "
             f'FILTER(?date >= "{year}-01-01T00:00:00Z"^^xsd:dateTime && ?date < "{year+1}-01-01T00:00:00Z"^^xsd:dateTime) '
             'SERVICE wikibase:label { bd:serviceParam wikibase:language "en". } } '
             f"ORDER BY ?imdb ?film LIMIT 100 OFFSET {offset}")
    try:
        rows = fetcher(query)
    except (OSError, ValueError, KeyError, TypeError):
        prior["catalog_cursor"] = (cursor+1)%len(years)
        raise
    targets = prior.setdefault("catalog_targets", {})
    for row in rows:
        title = row.get("filmLabel", {}).get("value", "")
        ident = row.get("imdb", {}).get("value", "")
        if title and re.fullmatch(r"tt[0-9]{7,}", ident):
            targets["title:"+str(year)+":"+normalized(title)] = dict(title=title, year=year, kind="movie_candidate")
    offsets[str(year)] = offset+100 if len(rows)==100 else 0
    prior["catalog_cursor"] = (cursor+1)%len(years)
    return targets

def public_catalog(query):
    url = "https://query.wikidata.org/sparql?" + urlencode(dict(query=query, format="json"))
    with urlopen(Request(url, headers={"User-Agent":"Global-IPTV-Hub/1.0 (metadata catalog)","Accept":"application/sparql-results+json"}), timeout=25) as response:
        return json.loads(response.read(4000000))["results"]["bindings"]

def title_targets(now):
    return {f"title:{year}:{normalized(title)}": dict(title=title, year=year, kind="movie_candidate") for year, titles in SEEDS.items() if release_year(year, now.year) for title in titles}


def normalized(title):
    title = re.sub(r"\s*\(\d{4}\)\s*$", "", str(title or ""))
    return " ".join(re.findall(r"\w+", title.casefold()))

def lookup(title, year, key):
    params = urlencode(dict(apikey=key, t=title, y=year, type="movie", r="json"))
    with urlopen(Request("https://www.omdbapi.com/?" + params, headers={"User-Agent":"Global-IPTV-Hub/1.0","Accept":"application/json"}), timeout=12) as response:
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
               original_languages=[x.strip() for x in str(result.get("Language","")).split(",") if x.strip()], language_reference="https://www.omdbapi.com/",
               imdb_reference=f"https://www.imdb.com/title/{ident}/", country_reference="https://www.omdbapi.com/",
               title=title, year=year, metadata_provider="OMDb", genre=result.get("Genre"), genre_reference="https://www.omdbapi.com/")
    return row if film_preference(row) and verified_fiction(row) else None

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
            if old.get("scope_version")==3 and now-datetime.fromisoformat(old["checked_at"]) < timedelta(days=7 if old.get("status")!="error" else 1):
                continue
        except (KeyError, ValueError, TypeError):
            pass
        eligible.append((-year, ident, title))
    eligible.sort(key=lambda x: (not x[1].startswith("title:"), x[0], x[1]))
    for negyear, ident, title in eligible[:limit]:
        try:
            row = evidence(title, -negyear, fetcher(normalized_query(title), -negyear))
            items[ident] = dict(row or {}, status="matched" if row else "unconfirmed_or_outside_scope", checked_at=now.isoformat(), scope_version=3)
        except (OSError, ValueError, TypeError, KeyError) as exc:
            items[ident] = dict(items.get(ident,{}), status="error", error_code="HTTP_"+str(exc.code) if isinstance(exc, HTTPError) else type(exc).__name__, checked_at=now.isoformat(), scope_version=3)
    prior["last_report"] = dict(attempted=min(limit,len(eligible)), matched=sum(x.get("status")=="matched" for x in items.values()), errors=sum(x.get("status")=="error" for x in items.values()), catalog_titles=len(prior.get("catalog_targets", {})))
    return prior

def normalized_query(title):
    return re.sub(r"\s*\(\d{4}\)\s*$", "", title).strip()

def main():
    key = os.environ.get("OMDB_API_KEY")
    if not key:
        print("Film metadata: OMDB_API_KEY not configured; existing metadata preserved")
        return
    try:
        control = lookup("Dune: Part Two", 2024, key.strip())
        if control.get("Response") != "True" or control.get("imdbID") != "tt15239678":
            print("OMDb control: response not verified; check activation and quota")
            return
        print("OMDb control: verified title identity")
    except (OSError, ValueError, TypeError, KeyError) as exc:
        print("OMDb control failed:", "HTTP_"+str(exc.code) if isinstance(exc, HTTPError) else type(exc).__name__)
        return
    key = key.strip()
    path = ROOT/"data/vod_film_metadata.json"
    prior = json.loads(path.read_text()) if path.exists() else {}
    candidates = json.loads((ROOT/"data/vod_discovery.json").read_text())["candidates"]
    now = datetime.now(timezone.utc)
    candidates.update(title_targets(now))
    try:
        candidates.update(catalog_targets(now, public_catalog, prior))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print("Public catalog unavailable:", "HTTP_"+str(exc.code) if isinstance(exc, HTTPError) else type(exc).__name__)
        candidates.update(prior.get("catalog_targets", {}))
    result = refresh(candidates, prior, lambda t,y: lookup(t,y,key), now)
    atomic_write(path,json.dumps(result,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps(result["last_report"]))

if __name__ == "__main__":
    main()
