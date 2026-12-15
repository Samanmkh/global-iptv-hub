"""Prepare independent monitoring reports without writing the live inputs."""
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

OUTPUT = Path("monitoring")
SCHEDULES = {"probe_streams": ("Probe streams", 2), "vod_refresh": ("Refresh VOD catalog", 6)}
FAILURES = {"failure", "timed_out", "cancelled", "action_required", "startup_failure"}


def read(name):
    path = OUTPUT / name
    return json.loads(path.read_text()) if path.exists() else None


def write(name, payload):
    (OUTPUT / name).write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n")


def execution_report(now):
    findings = []
    alerts = []
    for key, (name, hours) in SCHEDULES.items():
        runs = read(f"{key}.json") or []
        scheduled = next((run for run in runs if run["event"] == "schedule"), None)
        dispatch = next((run for run in runs if run["event"] == "workflow_dispatch"), None)
        for run in (scheduled, dispatch):
            if run:
                findings.append(dict(run, key=f"{key}:{run['id']}", workflow=name))
        if scheduled is None:
            continue
        run_id = scheduled["id"]
        if scheduled.get("conclusion") in FAILURES:
            alerts.append({"key": f"{key}-failure-{run_id}", "workflow": name,
                           "message": f"Scheduled run ended with {scheduled['conclusion']}.",
                           "url": scheduled["html_url"]})
        started = datetime.fromisoformat(scheduled["created_at"])
        if now - started > timedelta(hours=hours, minutes=90):
            alerts.append({"key": f"{key}-late-after-{run_id}", "workflow": name,
                           "message": "Latest visible scheduled run is past the configured interval plus 90 minutes.",
                           "url": scheduled["html_url"]})
    return findings, alerts


def main():
    now = datetime.now(timezone.utc)
    stamp = now.isoformat()
    findings, alerts = execution_report(now)
    write("iptv-execution.json", {"version": 1, "monitor": "iptv-execution",
                                 "as_of": stamp, "findings": findings, "alerts": alerts})
    review = read("football_event_review.json") or {}
    guide = review.get("licensed_viewing_guide") or {}
    generated = guide.get("generated")
    fresh = False
    if generated:
        age = now - datetime.fromisoformat(generated)
        fresh = timedelta(0) <= age <= timedelta(hours=24)
    findings = [
        {"key": f"timezone-football:{match['match_id']}",
         "fixture_id": match["match_id"],
         "evidence_url": match["source_url"],
         "country_listings": match["country_listings"],
         "status": "documented_lead", "playback_verified": False}
        for match in guide.get("matches", [])
    ] if fresh and guide.get("status") == "ok" else []
    write("football.json", {"version": 1, "monitor": "football", "as_of": stamp,
                            "provider_generated": generated, "findings": findings,
                            "status": "available" if fresh and guide.get("status") == "ok"
                            else "unavailable_or_stale"})


if __name__ == "__main__":
    main()
