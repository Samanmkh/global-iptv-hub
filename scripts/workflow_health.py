"""Combine cadence evidence with failures across main-branch workflows."""
from datetime import datetime, timedelta

from schedule_recovery import SLOTS

BAD = {"failure", "timed_out", "cancelled", "action_required", "startup_failure", "stale"}


def summarize(read, now):
    records, alerts = {}, {}
    def remember(key, name, run):
        ident = f"{key}:{run['id']}"
        records[ident] = dict(run, key=ident, workflow=name)

    def warn(code, name, message, run):
        alerts[code] = dict(key=code, workflow=name, message=message, url=run["html_url"])

    for key, (minutes, _, grace, _) in SLOTS.items():
        runs = read(key + ".json") or []
        if not runs:
            continue
        name = runs[0].get("name", key)
        for event in ("schedule", "workflow_dispatch", "workflow_run", "push"):
            first = next((r for r in runs if r["event"] == event), None)
            if first:
                remember(key, name, first)
        completed = [r for r in runs if r["status"] == "completed"]
        last = next((r for r in completed if r["conclusion"] == "success"), None)
        if last:
            remember(key, name, last)
        elapsed = timedelta(minutes=minutes + max(grace, 30))
        if not last or now - datetime.fromisoformat(last["updated_at"]) > elapsed:
            if not last or not any(r["status"] != "completed" and
                    now - datetime.fromisoformat(r["created_at"]) < timedelta(minutes=65) for r in runs):
                item = last or runs[-1]
                warn(f"{key}-late-after-{item['id']}", name,
                     "No recent successful completion across primary and backup triggers.", item)
        for run in runs:
            if run["status"] != "completed" and now - datetime.fromisoformat(run["created_at"]) > timedelta(minutes=65):
                warn(f"{key}-stuck-{run['id']}", name, "Pending for over 65 minutes.", run)
        native = next((r for r in runs if r["event"] == "schedule"), None)
        remember(key, name, runs[0])
        if native and now - datetime.fromisoformat(native["created_at"]) > timedelta(minutes=minutes+90):
            records[f"{key}:{native['id']}"]["native_late"] = True
    # Include checks, manual diagnostics and the recovery workflow. Skip superseded cancellations.
    for run in read("recent.json") or []:
        if run["conclusion"] not in BAD or now - datetime.fromisoformat(run["updated_at"]) > timedelta(hours=2):
            continue
        key = run["path"].split("/")[-1].split(".")[0]
        name = run["name"]
        remember(key,name,run)
        if run["conclusion"] != "cancelled":
            warn(f"{key}-failure-{run['id']}",name,
                 f"{run['event']} ended with {run['conclusion']}.",run)
    return list(records.values()), list(alerts.values())
