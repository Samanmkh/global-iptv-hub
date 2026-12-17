"""Report metadata, approved sources and delivery separately. No automatic rights approval."""
import json
from pathlib import Path
from datetime import datetime, timezone
from playlist_guard import atomic_write
from vod_scope import film_preference

ROOT=Path(__file__).resolve().parents[1]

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
    report=dict(checked_at=datetime.now(timezone.utc).isoformat(),metadata_confirmed=len(targets),selected_movies=promotion.get("movies",0),targets=targets,device_playback="not_verified_by_server")
    atomic_write(ROOT/"data/vod_readiness.json",json.dumps(report,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps({"vod_readiness":{k:v for k,v in report.items() if k!="targets"}}))

if __name__=="__main__":
    main()
