"""Collect metadata and build technical-only candidates without granting publication approval."""
import concurrent.futures as cf
from discovery_queue import public_candidate, select as select_probe_candidates
import argparse
import datetime as dt
import hashlib
import json
import re
import urllib.request
from collections import Counter, defaultdict
from urllib.parse import urlsplit
from validate_sources import ROOT, LIMIT, TIMEOUT, inspect
from identity import alias_index, resolve, enrich, probe_priority
from playlist_metadata import logo_index

def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()

def fetch(source):
    req = urllib.request.Request(source["url"], headers={"User-Agent":"GlobalIPTVHub-source-validator/1.0","Accept-Encoding":"identity"})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as response:
        body = response.read(LIMIT+1)
    if len(body)>LIMIT:
        raise ValueError("size limit")
    fmt, count, status = inspect(body, source["kind"])
    if status != "valid":
        raise ValueError(status)
    if body.startswith(b'\x1f\x8b'):
        import gzip, io
        with gzip.GzipFile(fileobj=io.BytesIO(body)) as f:
            body=f.read(LIMIT+1)
    return fmt, body.decode("utf-8-sig", errors="replace")

def parse_m3u(text):
    pending=None
    for raw in text.splitlines():
        line=raw.strip()
        if line.startswith("#EXTINF:"):
            # Split at first comma outside quoted attributes.
            match=re.match(r'^#EXTINF:((?:[^",]|"[^"]*")*),(.*)$',line)
            pending=None
            if match:
                attrs=dict(re.findall(r'([\w-]+)="([^"]*)"',match[1]))
                pending={"title":match[2].strip(),"channel":attrs.get("tvg-id",""),"group":attrs.get("group-title",""),"language":attrs.get("tvg-language",""),"logo":attrs.get("tvg-logo","")}
        elif line and not line.startswith("#"):
            if pending and line.startswith(("https://","http://")):
                yield dict(pending,url=line)
            pending=None

def identity(row, channels, feeds):
    raw=str(row.get("channel") or "")
    channel, sep, feed=raw.partition("@")
    feed=str(row.get("feed") or feed or "")
    if channel in channels:
        if not feed:
            main=feeds.get(channel,[])
            if len(main)==1:
                feed=main[0]
        return ("id:"+channel+"@"+(feed or "unspecified"), channel, feed)
    # Do not automatically merge unknown names or regional/language feeds.
    return ("unresolved:"+digest(row["url"]), "", "")

def safe_url(url):
    try:
        u=urlsplit(url)
        return u.scheme in ("http","https") and bool(u.hostname) and not u.username and not u.password and not re.search(r"(?i)(?:[?&](?:token|key|password|username|auth|sig|signature|access_token)=|/live/[^/]+/[^/]+/)",url)
    except ValueError:
        return False

def football_monitor_candidates(findings, favorites):
    """Use reviewed LG feeds to turn broadcaster leads into technical candidates."""
    def name_key(value):
        return " ".join(re.findall(r"\w+", str(value or "").casefold()))

    by_name = defaultdict(list)
    for favorite in favorites:
        if not favorite.get("source") or favorite.get("manifest_check") != "public_media_playlist":
            continue
        name = re.sub(r" \((?:fixed variant|English FAST|English)\)$", "", favorite["name"])
        by_name[name_key(name)].append(favorite)

    reviewed = {favorite["url"]: favorite for group in by_name.values() for favorite in group}
    seen = {}
    matched = set()
    for finding in findings:
        if not isinstance(finding, dict) or not finding.get("evidence_url"):
            continue
        direct = finding.get("direct_m3u")
        if direct:
            matches = [reviewed[direct]] if isinstance(direct, str) and direct in reviewed else []
        else:
            matches = by_name.get(name_key(finding.get("broadcaster")), [])
        for favorite in matches:
            url = favorite["url"]
            candidate = public_candidate({"url": url}, {"priority": "P1"})
            if candidate:
                seen[url] = dict(candidate, monitor_feed_name=favorite["name"])
                matched.add(str(finding.get("key") or finding["evidence_url"]))
    return list(seen.values()), len(matched)


def load_football_monitor():
    try:
        monitor = json.loads((ROOT / "data/monitoring/football.json").read_text())
        favorites = json.loads((ROOT / "config/manual_tv_test.json").read_text())
        return football_monitor_candidates(monitor["findings"], favorites["streams"])
    except (OSError, ValueError, KeyError, TypeError):
        return [], 0


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--probe-discovery",action="store_true")
    args=parser.parse_args()
    probe_records=[]
    registry=json.loads((ROOT/"config/sources.yml").read_text())
    selected=[s for s in registry["sources"] if s["kind"]=="m3u" or s["id"] in {"iptv_org_channels","iptv_org_feeds","iptv_org_streams","iptv_org_logos"}]
    docs={}
    errors={}
    with cf.ThreadPoolExecutor(max_workers=4) as pool:
        futures={pool.submit(fetch,s):s for s in selected}
        for f in cf.as_completed(futures):
            s=futures[f]
            try:
                docs[s["id"]]=f.result()
            except Exception as e:
                errors[s["id"]]=type(e).__name__
    def data(key):
        return json.loads(docs[key][1]) if key in docs else []
    channels={r["id"]:r for r in data("iptv_org_channels") if isinstance(r,dict) and r.get("id")}
    if not channels:
        raise SystemExit("Required channel metadata unavailable")
    feed_rows={(r.get("channel"),r.get("id")):r for r in data("iptv_org_feeds")}
    mains=defaultdict(list)
    for (channel,feed),r in feed_rows.items():
        if r.get("is_main") and feed:
            mains[channel].append(feed)
    aliases=alias_index(channels,feed_rows)
    inventory={}
    methods=Counter()
    url_sources=defaultdict(set)
    counts=Counter()
    skipped=0
    for source in sorted(docs):
        fmt,body=docs[source]
        if fmt=="m3u":
            rows=parse_m3u(body)
        elif source=="iptv_org_streams":
            rows=json.loads(body)
        else:
            continue
        for row in rows:
            url=row.get("url")
            if not isinstance(url,str) or not safe_url(url):
                skipped+=1
                continue
            counts[source]+=1
            channel,feed,method=resolve(row,channels,feed_rows,aliases)
            if channel and not feed and len(mains.get(channel,[]))==1:
                feed=mains[channel][0]
            key="id:"+channel+"@"+(feed or "unspecified") if channel else "unresolved:"+digest(url)
            methods[method]+=1
            meta=channels.get(channel,{})
            fm=feed_rows.get((channel,feed),{})
            info=enrich(row,meta,fm)
            item=inventory.setdefault(key,dict(info,channel_id=channel or None,feed_id=feed or None,streams={},publication_status="pending"))
            for field in ("languages","categories"):
                item[field]=sorted(set(item[field])|set(info[field]))
            item["football_candidate"]=item["football_candidate"] or info["football_candidate"]
            item["priority"]=probe_priority(item)
            if not item["network"]:
                item["network"]=info["network"]
            h=digest(url)
            item["streams"].setdefault(h,set()).add(source)
            url_sources[h].add(source)
            if args.probe_discovery:
                probe_records.append(({"url":url},{"channel_id":channel,"priority":item["priority"],"inventory_key":key}))
    # Only publish aggregate diagnostics; candidate URLs/credentials are not exported.
    summary={"checked_at":dt.datetime.now(dt.timezone.utc).isoformat(),"registry_version":registry["version"],"documents_collected":len(docs),"document_errors":errors,"source_entries":dict(counts),"total_entries":sum(counts.values()),"unique_url_hashes":len(url_sources),"candidate_channel_feed_keys":len(inventory),"resolved_keys":sum(bool(r["channel_id"]) for r in inventory.values()),"unresolved_keys":sum(not r["channel_id"] for r in inventory.values()),"skipped_url_entries":skipped,"countries":dict(Counter(r["country"] or "unknown" for r in inventory.values())),"languages":dict(Counter(lang for r in inventory.values() for lang in r["languages"])),"priorities":dict(Counter(r["priority"] for r in inventory.values())),"published_streams":0}
    target=ROOT/"reports"
    target.mkdir(exist_ok=True)
    (target/"collection_summary.json").write_text(json.dumps(summary,indent=2)+"\n")
    summary["identity_methods"]=dict(methods)
    summary["football_candidates"]=sum(r["football_candidate"] for r in inventory.values())
    summary["english_football_candidates"]=sum(r["football_candidate"] and "eng" in r["languages"] for r in inventory.values())
    summary["networks"]=dict(Counter(r["network"] for r in inventory.values() if r["network"]))
    (target/"collection_summary.json").write_text(json.dumps(summary,indent=2)+"\n")
    # Persistent metadata snapshot, with hashes only; raw URLs remain unexported.
    records=[]
    for key,item in sorted(inventory.items()):
        records.append(dict(item,key=key,alt_names=channels.get(item["channel_id"],{}).get("alt_names") or [],streams={h:sorted(src) for h,src in item["streams"].items()}))
    (target/"channel_inventory.json").write_text(json.dumps(records,ensure_ascii=False)+"\n",encoding="utf-8")
    logos=logo_index(data("iptv_org_logos"))
    logo_counts=[dict(channel_id=k[0],feed_id=k[1],count=len(v)) for k,v in sorted(logos.items())]
    (target/"logo_candidates.json").write_text(json.dumps(logo_counts)+"\n")
    summary["logo_candidate_keys"]=len(logos)
    resolved=[r for r in records if r.get("channel_id")]
    summary["logo_exact_feed_matches"]=sum(bool(logos.get((r["channel_id"],r.get("feed_id") or ""))) for r in resolved)
    summary["logo_channel_fallback_matches"]=sum(bool(not logos.get((r["channel_id"],r.get("feed_id") or "")) and logos.get((r["channel_id"],""))) for r in resolved)
    if args.probe_discovery:
        rules=json.loads((ROOT/"config/probe_rules.json").read_text())["rules"]
        existing=[]
        for file in ("approved_streams.json","pilot_streams.json"):
            existing+=json.loads((ROOT/"config"/file).read_text())["streams"]
        # Finalize priority after all source metadata has been merged.
        for _,meta in probe_records:
            meta["priority"]=inventory[meta["inventory_key"]]["priority"]
        probe_records.sort(key=lambda pair:pair[1]["priority"])
        candidates=select_probe_candidates(probe_records,rules,existing,limit=None,automatic=True)
        from scheduling import mark_international_targets
        groups=json.loads((ROOT/"config/channel_expansion_targets.json").read_text())["groups"]
        mark_international_targets(candidates, inventory.values(), groups)
        monitor_candidates, matched_findings = load_football_monitor()
        known_urls = {row["url"] for row in candidates + existing}
        new_monitor_candidates = [row for row in monitor_candidates if row["url"] not in known_urls]
        candidates.extend(new_monitor_candidates)
        summary["football_monitor_intake"] = {
            "matched_findings": matched_findings,
            "eligible_reviewed_feeds": len(monitor_candidates),
            "new_to_probe_inventory": len(new_monitor_candidates),
            "feeds": [
                {"name": row["monitor_feed_name"], "url_hash": digest(row["url"]),
                 "new_to_probe_inventory": row["url"] not in known_urls}
                for row in monitor_candidates
            ],
        }
        summary["unidentified_probe_candidates"]=sum(not r.get("channel_id") for r in candidates)
        summary["probe_priorities"]=dict(Counter(r["priority"] for r in candidates))
        # Runtime-only file, excluded from artifacts and git staging.
        path=target/"runtime_probe_candidates.json"
        path.write_text(json.dumps({"streams":candidates}),encoding="utf-8")
        path.chmod(0o600)
        summary["discovered_probe_candidates"]=len(candidates)
        # Hash-only eligibility snapshot survives deletion of the runtime URL file.
        (target/"eligible_candidate_hashes.json").write_text(json.dumps(sorted({digest(s["url"]) for s in candidates+existing}))+"\n")
    (target/"collection_summary.json").write_text(json.dumps(summary,indent=2)+"\n")
    print(json.dumps(summary,ensure_ascii=False))
if __name__=="__main__":
    main()
