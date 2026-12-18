"""Write a compact, URL-free progress snapshot and GitHub job summary."""
import json
import os
from pathlib import Path
from collections import Counter

ROOT=Path(__file__).resolve().parents[1]
def summarize(health, collection, playlist):
    schedule=health["schedule"]
    history=health["history"]
    return dict(eligible=health["eligible"],tested_this_run=health["tested"],
        successful_this_run=health["successful"],new_this_run=schedule["selected_new"],
        retries_this_run=schedule["selected_retry"],
        unseen_remaining=max(0,schedule["unseen"]-schedule["selected_new"]),
        historical_tested=len(history),historical_ever_successful=sum(r["successes"]>0 for r in history),
        queue_by_priority=schedule.get("inventory_by_priority",{}),
        source_candidate_priorities=collection.get("probe_priorities",{}),
        successful_rechecks=schedule.get("selected_success_recheck",0),
        by_priority={p:{"tested":sum(r.get("priority","P3")==p for r in health["results"]),"passed":sum(r.get("priority","P3")==p and r["success"] for r in health["results"])} for p in ("P0","P1","P2","P3")},
        failures=dict(Counter(r.get("error","unknown") for r in health["results"] if not r["success"])),
        probe_lg_comparison={
            "decoded_av_with_h264_buffering_warning": sum(
                r.get("decode_observation") == "decoded_av_with_h264_buffering_warning" for r in health["results"]
            ),
            "lg_played_at_previous_test": sum(r.get("lg_observed_status") == "played" for r in health["results"]),
            "lg_played_but_strict_failed": sum(
                r.get("lg_observed_status") == "played" and not r["success"] for r in health["results"]
            ),
            "lg_no_playback_at_previous_test": sum(
                r.get("lg_observed_status") == "no_playback" for r in health["results"]
            ),
        },
        source_documents=collection["documents_collected"],source_errors=len(collection["document_errors"]),
        unique_url_hashes=collection["unique_url_hashes"],published=bool(playlist.get("published",False)),
        playlist_selected=playlist.get("selected",0))

def main():
    reports=ROOT/"reports"
    result=summarize(*(json.loads((reports/name).read_text()) for name in
        ("health_summary.json","collection_summary.json","playlist_summary.json")))
    live= json.loads((reports/"health_summary.json").read_text())
    publication=json.loads((reports/"test_playlist_summary.json").read_text())
    result["live_review_stages"]={k:live.get(k,0) for k in ("technical_test_only_candidates","technical_test_only_this_run","technical_test_only_passed")}
    result["live_review_stages"].update(technical_review_count=publication.get("technical_review_count",0),
        publication_withheld=publication.get("publication_withheld"),automatic_selected=publication.get("included",0),
        manual_selected=publication.get("manual_tv_test_count",0))
    stability=json.loads((reports/"stability_summary.json").read_text())
    result["iran_stability"]={k:stability.get(k,0) for k in ("iran_duration","iran_tested","iran_passed","iran_paired_targets_tested")}
    result["iran_stability"]["diagnostics"]=stability.get("iran_diagnostics",{})
    inventory=json.loads((reports/"channel_inventory.json").read_text())
    from scheduling import CORE_IDS
    found={str(item.get("channel_id") or "").casefold() for item in inventory}
    result["core_identity_coverage"]={"catalogued_ids":sorted(CORE_IDS & found),"not_catalogued_ids":sorted(CORE_IDS-found),"note":"Exact ID inventory only; aliases may represent the same channel; not proof of playback."}
    from group_channels import groups
    from collections import defaultdict
    memberships=defaultdict(set)
    for item in inventory:
        cid=item.get("channel_id")
        if cid:
            for group in groups(item):
                memberships[group].add(cid)
    result["group_identity_counts"]={g:len(ids) for g,ids in sorted(memberships.items())}
    backups=json.loads((reports/"health_summary.json").read_text()).get("backup_preview",{})
    result["backup_preview_summary"]={"identities_tested":len(backups),"with_primary":sum(bool(v["primary_candidate"]) for v in backups.values()),"with_two_backup_hosts":sum(len(v["backup_candidates"])>=2 for v in backups.values()),"core":{cid:v for cid,v in backups.items() if cid.casefold() in CORE_IDS},"note":"Host diversity is not proof of independent origin or identical feed; preview only."}
    quality=json.loads((reports/"health_summary.json").read_text()).get("quality_preview",[])
    result["quality_preview_summary"]={"feeds":len(quality),"with_options":sum(bool(x["options"]) for x in quality),"with_three_distinct_host_options":sum(len(x["options"])==3 for x in quality),"independent_origins_verified":False,"publication_approved":False}
    media_path=ROOT/"data/media_recency.json"
    media=json.loads(media_path.read_text()) if media_path.exists() else {}
    media_rows=media.get("channels",[])
    schedule=json.loads((reports/"health_summary.json").read_text())["schedule"]
    result["media_recency_summary"]={"checked_at":media.get("checked_at"),
        "feeds":len(media_rows),"recent_candidates":sum(r.get("status")=="recent_schedule_candidate" for r in media_rows),
        "reserved_selected":schedule.get("recent_media_reserved_selected",0),
        "playback_verified":False}
    result["trigger"]=os.getenv("RUN_TRIGGER","local")
    result["run_id"]=os.getenv("GITHUB_RUN_ID","local")
    result["checked_at"]=json.loads((reports/"collection_summary.json").read_text())["checked_at"]
    path=ROOT/"data/progress.json"
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(result,indent=2)+"\n")
    if os.getenv("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"],"a") as f:
            f.write("## IPTV experimental progress\n\n| Metric | Value |\n|---|---:|\n")
            for key,value in result.items():
                if not isinstance(value,dict):
                    f.write(f"| {key} | {value} |\n")
    print(json.dumps(result))
if __name__=="__main__":
    main()
