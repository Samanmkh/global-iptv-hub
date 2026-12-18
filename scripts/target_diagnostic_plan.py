"""Read-only target diagnostic plan; no network, publication or health mutations."""
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
TARGETS=("OXIR","4U","YourTime","ARAX","AFRA","AVA","Cafe Film")

def plan(snapshot):
    rows=[]
    for target in snapshot.get("targets",[]):
        if target.get("target") not in TARGETS:
            continue
        h=target.get("eligible_history",{})
        d=h.get("latest_failure_diagnostics",{})
        rows.append({"target":target["target"],
                     "eligible":target.get("eligible_stream_count",0),
                     "latest_failed":h.get("latest_failed",0),
                     "decoded_both":d.get("decoded_av",{}).get("both",0),
                     "exit_zero":d.get("exit_status",{}).get("zero",0),
                     "detail_evidence_missing":d.get("detail_evidence_missing"),
                     "next_action":"review_diagnostic_access_and_exact_identity"})
    return {"version":1,"snapshot_checked_at":snapshot.get("checked_at"),
            "network_probes":0,"publication_changed":False,
            "targets":rows,"note":"Aggregate historical observations only; decoded_both and exit_zero are separate counts. No permission or playback inferred."}

def main():
    snapshot=json.loads((ROOT/"data/channel_target_snapshot.json").read_text())
    report=ROOT/"reports/target_diagnostic_plan.json"
    report.parent.mkdir(exist_ok=True)
    report.write_text(json.dumps(plan(snapshot),indent=2)+"\n")

if __name__=="__main__":
    main()
