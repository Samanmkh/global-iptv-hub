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
        failures=dict(Counter(r.get("error","unknown") for r in health["results"] if not r["success"])),
        source_documents=collection["documents_collected"],source_errors=len(collection["document_errors"]),
        unique_url_hashes=collection["unique_url_hashes"],published=bool(playlist.get("published",False)),
        playlist_selected=playlist.get("selected",0))

def main():
    reports=ROOT/"reports"
    result=summarize(*(json.loads((reports/name).read_text()) for name in
        ("health_summary.json","collection_summary.json","playlist_summary.json")))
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
