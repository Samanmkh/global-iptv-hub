"""Conservative metadata enrichment for candidate channel/feed identities."""
import re
import unicodedata
from collections import defaultdict
from urllib.parse import urlsplit

def normalize(name):
    name=unicodedata.normalize("NFKC",str(name or "")).casefold()
    name=re.sub(r"\s*[\[(](?:sd|hd|fhd|uhd|4k|[0-9]{3,4}p)[\])]\s*$","",name)
    return " ".join(re.findall(r"\w+",name,flags=re.UNICODE))

def alias_index(channels, feed_rows):
    index=defaultdict(set)
    for cid,meta in channels.items():
        for name in [meta.get("name"),*(meta.get("alt_names") or [])]:
            if normalize(name):
                index[normalize(name)].add(cid)
    return index

def resolve(row, channels, feed_rows, aliases):
    raw=str(row.get("channel") or "")
    cid,_,suffix=raw.partition("@")
    explicit=str(row.get("feed") or suffix or "")
    if cid in channels:
        return cid, explicit, "id"
    # Exact URL equality is handled separately. Never fuzzy-merge channel names.
    names=aliases.get(normalize(row.get("title")),set())
    country=str(row.get("country") or "").upper()
    if country:
        names={c for c in names if channels[c].get("country")==country}
    if len(names)==1:
        cid=next(iter(names))
        # A channel with several feeds requires explicit identification.
        variants=[f for c,f in feed_rows if c==cid]
        if len(variants)<=1:
            return cid, variants[0] if variants else "", "exact_alias"
    return "", "", "unresolved"

LANGS={"english":"eng","en":"eng","eng":"eng","persian":"fas","farsi":"fas","fa":"fas","fas":"fas","pes":"fas","فارسی":"fas"}
NETWORKS={"gem":"GEM","persiana":"Persiana","ava":"AVA","bbc":"BBC","itv":"ITV","discovery":"Discovery","trt":"TRT","espn":"ESPN","national geographic":"National Geographic"}

SPORTS_NETWORKS={"tnt sports":"TNT Sports","sky sports":"Sky Sports","sky sport":"Sky Sports","sky calcio":"Sky Sports","bein sports":"beIN SPORTS","bein sport":"beIN SPORTS","be in sports":"beIN SPORTS","astro supersport":"Astro Sports","astro arena":"Astro Sports","astro sports":"Astro Sports","supersport":"SuperSport","super sport":"SuperSport","espn":"ESPN","fox sports":"Fox Sports","sportsnet":"Sportsnet","tsn":"TSN","dazn":"DAZN","eurosport":"Eurosport","sport tv":"Sport TV","premier sports":"Premier Sports","fifa":"FIFA+","sportitalia":"Sportitalia","movistar deportes":"Movistar Sports","movistar liga de campeones":"Movistar Sports"}

def sports_network(name):
    n=normalize(name)
    return next((v for k,v in SPORTS_NETWORKS.items() if n==k or n.startswith(k+" ")),None)

def non_sports_news(name):
    n=normalize(name)
    compact=n.replace(" ","")
    return any(compact.startswith(x) for x in ("france24","trtworld","dwwenglish","dwenglish","voapersian"))

def probe_priority(item):
    languages=set(item.get("languages") or [])
    if languages & {"fas","pes"} or str(item.get("country") or "").upper()=="IR":
        return "P0"
    if not non_sports_news(item.get("name")) and (item.get("football_candidate") or "sports" in item.get("categories",[]) or sports_network(item.get("name"))):
        return "P1"
    return "P2" if "eng" in languages else "P3"

def enrich(row, meta, feed):
    languages=set(feed.get("languages") or [])
    # Source claims are hints, never verified audio.
    hints={LANGS[x.strip().casefold()] for x in re.split(r"[,;/|]",str(row.get("language") or "")) if x.strip().casefold() in LANGS}
    if not languages:
        languages=hints
    name=meta.get("name") or row.get("title") or "Unknown"
    categories=set(meta.get("categories") or [])
    group=normalize(row.get("group"))
    for c in ("movies","series","sports","documentary","news","music","kids","travel","cooking","education","entertainment"):
        if c in group.split():
            categories.add(c)
    football=bool(re.search(r"\b(football|soccer|fifa|golazo|solocalcio)\b",normalize(name)+" "+group))
    sport_brand=sports_network(name)
    if sport_brand:
        categories.add("sports")
    if football:
        categories.update(("football","sports"))
    if non_sports_news(name):
        categories.difference_update(("sports","football"))
        categories.add("news")
        football=False
    network=sport_brand or meta.get("network")
    if not network:
        n=normalize(name)
        network=next((v for k,v in NETWORKS.items() if n==k or n.startswith(k+" ")),None)
    priority=probe_priority(dict(name=name,country=meta.get("country"),languages=languages,categories=categories,football_candidate=football))
    return {"name":name,"country":meta.get("country"),"languages":sorted(languages),"categories":sorted(categories),"network":network,"priority":priority,"football_candidate":football,"language_verified":False}
