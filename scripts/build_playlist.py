"""Build an M3U from explicitly approved, recently healthy candidates only."""
import hashlib
import json
import sqlite3
import re
from pathlib import Path
from ranking import rank
from playlist_guard import save_snapshot, atomic_write
from playlist_metadata import enrich_metadata, public_metadata_url
from group_channels import groups
from probe_streams import eligible

ROOT=Path(__file__).resolve().parents[1]

def clean(value):
    return re.sub(r'[\x00-\x1f\x7f"]',' ',str(value or "")).strip()

def technical_alternatives(rows, rankings):
    """Rank healthy alternatives independently of publication approval; preview only."""
    pools={}
    for row in rows:
        r=rankings.get(row["id"],{})
        if not eligible(row) or r.get("state")!="healthy_candidate" or not r.get("latest_success"):
            continue
        if r.get("url_hash")!=hashlib.sha256(row["url"].encode()).hexdigest():
            continue
        if not row.get("channel_id") or not row.get("name"):
            continue
        key=(row["channel_id"],row.get("feed_id") or "")
        pools.setdefault(key,[]).append((r.get("score") or 0,row))
    out={}
    for key,pool in sorted(pools.items()):
        ordered=sorted(pool,key=lambda x:(-x[0],x[1]["id"]))
        seen=set()
        unique=[]
        for _,row in ordered:
            if row["url"] not in seen:
                unique.append(row)
                seen.add(row["url"])
        out[key]=unique
    return out

def alternatives(rows, rankings):
    """Final publication selection; test-only candidates cannot enter the playlist."""
    return technical_alternatives([r for r in rows if r.get("status")=="approved"],rankings)

def choose(rows, rankings):
    return [pool[0] for pool in alternatives(rows,rankings).values()]

def selection_report(pools, rankings):
    return [dict(channel_id=key[0],feed_id=key[1],primary_id=pool[0]["id"],
        backups=[dict(id=r["id"],score=rankings[r["id"]].get("score")) for r in pool[1:]])
        for key,pool in pools.items()]

def render(rows):
    epg=sorted({r["epg_url"] for r in rows if public_metadata_url(r.get("epg_url"))})
    lines=['#EXTM3U x-tvg-url="'+",".join(epg)+'"' if epg else "#EXTM3U"]
    for row in sorted(rows,key=lambda r:(r.get("priority","P3"),r["name"],r["id"])):
        name=clean(row["name"])
        cid=clean(row.get("epg_id") or row["channel_id"])
        logo=' tvg-logo="'+clean(row["logo_url"])+'"' if public_metadata_url(row.get("logo_url")) else ""
        for group in groups(row):
            lines.extend([f'#EXTINF:-1 tvg-id="{cid}" tvg-name="{name}"{logo} group-title="{clean(group)}",{name}',row["url"]])
    return "\n".join(lines)+"\n"

def rank_rows(db,rows):
    rankings={}
    for row in rows:
        current=db.execute("SELECT url_hash FROM streams WHERE id=?",(row["id"],)).fetchone()
        if not current:
            continue
        checks=[dict(checked_at=t,success=bool(ok),result=json.loads(result)) for t,ok,result in db.execute("SELECT checked_at,success,result FROM checks WHERE stream_id=?",(row["id"],))]
        rankings[row["id"]]=dict(rank(checks),url_hash=current[0])
    return rankings

def main():
    from live_review_registry import load_review_streams
    rows=load_review_streams(ROOT)
    target=ROOT/"reports"
    inv=target/"channel_inventory.json"
    inventory={(r["channel_id"],r.get("feed_id") or ""):r for r in json.loads(inv.read_text()) if r.get("channel_id")} if inv.exists() else {}
    mappings={(r["channel_id"],r.get("feed_id") or ""):r for r in json.loads((ROOT/"config/metadata_mappings.json").read_text())["mappings"]}
    rows=[enrich_metadata(r,inventory,{},mappings) for r in rows]
    with sqlite3.connect(ROOT/"data/health.sqlite") as db:
        rankings=rank_rows(db,rows)
    review_pools=technical_alternatives(rows,rankings)
    # The approval registry is consulted only at the final publication selection.
    publication_rows=json.loads((ROOT/"config/approved_streams.json").read_text())["streams"]
    publication_rows=[enrich_metadata(r,inventory,{},mappings) for r in publication_rows]
    with sqlite3.connect(ROOT/"data/health.sqlite") as db:
        final_rankings=rank_rows(db,publication_rows)
    pools=alternatives(publication_rows,final_rankings)
    selected=[pool[0] for pool in pools.values()]
    target=ROOT/"reports"
    target.mkdir(exist_ok=True)
    # Never replace a usable playlist with an empty result.
    report={"selected":len(selected),"logo_count":sum(public_metadata_url(r.get("logo_url")) for r in selected),"epg_count":sum(bool(r.get("epg_id") and public_metadata_url(r.get("epg_url"))) for r in selected),"backup_count":sum(len(p)-1 for p in pools.values()),"channels_with_backups":sum(len(p)>1 for p in pools.values()),"selection":selection_report(pools,final_rankings),"status":"ready_for_review" if selected else "no_eligible_streams","published":False}
    # Compare the stricter selection against the current release path without changing it.
    from backup_ranking import reviewed_selection
    from urllib.parse import urlsplit
    quality_path=target/"health_summary.json"
    quality=json.loads(quality_path.read_text()).get("quality_preview",[]) if quality_path.exists() else []
    # Quality score alone cannot recover stability or TV evidence; use explicit components.
    by_feed={(x["channel_id"],x["feed_id"]):{c["id"]:c for c in x["candidate_scores"]} for x in quality}
    origin_path=ROOT/"config/origin_reviews.json"
    origins=json.loads(origin_path.read_text()).get("reviews",{}) if origin_path.exists() else {}
    strict=[]
    for key,pool in review_pools.items():
        candidates=[]
        for row in pool:
            q=by_feed.get(key,{}).get(row["id"],{})
            components=q.get("components",{})
            host=urlsplit(row["url"]).hostname
            candidates.append(dict(rankings[row["id"]],id=row["id"],status=row["status"],
                channel_id=key[0],feed_id=key[1],host_key=host,score=q.get("score",0),
                stability=True if components.get("sustained")==35 else False if "sustained" in components else None,
                tv_status="played" if components.get("tv")==10 else "stalled" if "tv" in components else None))
        strict.append(dict(channel_id=key[0],feed_id=key[1],**reviewed_selection(candidates,origins)))
    report["reviewed_selection_preview"]=strict
    report["reviewed_selection_active"]=False
    report["technical_preview"]=selection_report(review_pools,rankings)
    report["technical_preview_only"]=True
    report["approved_stream_count"]=sum(r.get("status")=="approved" for r in publication_rows)
    collection=target/"collection_summary.json"
    source_errors=len(json.loads(collection.read_text()).get("document_errors",{})) if collection.exists() else 0
    # Preview snapshot remains a job-local artifact, not a deployed playlist.
    snapshot=ROOT/"data/playlist_snapshot.json"
    approved=[r for r in publication_rows if r.get("status")=="approved" and eligible(r)]
    report.update(save_snapshot(snapshot,selected,approved,render,source_errors))
    preview=target/"preview.m3u"
    if snapshot.exists():
        atomic_write(preview,json.loads(snapshot.read_text())["m3u"])
    else:
        preview.unlink(missing_ok=True)
    (target/"playlist_summary.json").write_text(json.dumps(report)+"\n")
    print(json.dumps(report))
if __name__=="__main__":
    main()
