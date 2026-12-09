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
    if football:
        categories.add("football")
    network=meta.get("network")
    if not network:
        n=normalize(name)
        network=next((v for k,v in NETWORKS.items() if n==k or n.startswith(k+" ")),None)
    priority="P1" if languages & {"eng","fas","pes"} else "P2" if football else "P3"
    return {"name":name,"country":meta.get("country"),"languages":sorted(languages),"categories":sorted(categories),"network":network,"priority":priority,"football_candidate":football,"language_verified":False}
