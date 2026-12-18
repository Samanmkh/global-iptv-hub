"""Report metadata, approved sources and delivery separately. No automatic rights approval."""
import json
from pathlib import Path
from datetime import datetime, timezone
from playlist_guard import atomic_write
from vod_scope import film_preference, verified_fiction, excluded_vod
from collections import Counter
from datetime import timedelta
from promote_vod import classify

ROOT=Path(__file__).resolve().parents[1]

def review_summary(history, approvals, now):
    """Technical evidence and publication status are independent; no URLs in output."""
    counts=Counter()
    for key,record in history.items():
        candidate=record.get("candidate",{})
        if excluded_vod(candidate):
            counts["outside_scope"]+=1
            continue
        try:
            fresh=timedelta(0)<=now-datetime.fromisoformat(record["checked_at"])<=timedelta(days=7)
        except (KeyError,TypeError,ValueError):
            fresh=False
        classification=classify(record)
        if not fresh:
            counts["stale"]+=1
        elif not record.get("success"):
            counts["technical_failed"]+=1
        elif (classification=="feature_length_candidate" or (
            classification=="series_identity_review" and 1200<=record["duration"]<=10800
            and record.get("codec")=="h264" and record.get("audio_codec")=="aac")) and record.get("end_ok") is True:
            counts["fresh_technical_pass"]+=1
            if approvals.get(key,{}).get("approved") is not True:
                counts["fresh_technical_pass_without_publication_approval"]+=1
        else:
            counts["other_review_required"]+=1
    return dict(counts)

def main():
    def load(name):
        p=ROOT/name
        return json.loads(p.read_text()) if p.exists() else {}
    metadata=load("data/vod_film_metadata.json")
    approvals=load("config/vod_publication_approvals.json").get("entries",{})
    promotion=load("data/vod_promotion_report.json")
    selected=promotion.get("classifications",{})
    targets={}
    for row in metadata.get("items",{}).values():
        if row.get("status")=="matched" and film_preference(row):
            targets[row["imdb_id"]]=dict(title=row["title"],year=row["year"],rating=row["imdb_rating"],status="authorized_source_required")
    for key,row in approvals.items():
        ident=row.get("imdb_id")
        if ident in targets and row.get("approved") is True:
            status="selected" if selected.get(key)=="selected" else "approved_source_pending_validation"
            if targets[ident]["status"]!="selected":
                targets[ident]["status"]=status
    now=datetime.now(timezone.utc)
    series=load("data/vod_series_metadata.json").get("items",{})
    episodes={row["episode_id"] for row in series.values() if row.get("status")=="matched" and row.get("episode_id") and verified_fiction(row)}
    report=dict(checked_at=now.isoformat(),metadata_confirmed=len(targets),episode_metadata_matches=len(episodes),
                technical_review=review_summary(load("data/vod_review_health.json").get("history",{}),approvals,now),
                selected_movies=promotion.get("movies",0),selected_episodes=promotion.get("episodes",0),targets=targets,device_playback="not_verified_by_server")
    atomic_write(ROOT/"data/vod_readiness.json",json.dumps(report,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps({"vod_readiness":{k:v for k,v in report.items() if k!="targets"}}))

if __name__=="__main__":
    main()
