"""Prepare independent monitoring reports without writing the live inputs."""
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

OUTPUT = Path("monitoring")


def read(name):
    path = OUTPUT / name
    return json.loads(path.read_text()) if path.exists() else None


def write(name, payload):
    (OUTPUT / name).write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n")


def execution_report(now):
    from workflow_health import summarize
    return summarize(read, now)


from monitor_football import supplement, timestamp, fetch_provider


def refresh_review(fixture, payload, now):
    from football_event_review import build_review, licensed_viewing_guide, read_json
    from broadcast_provider_trial import fixture_comparison
    data = Path(__file__).resolve().parents[1] / "data"
    review = build_review(fixture, read_json(data / "football_channel_snapshot.json"),
                          read_json(data / "football_schedule_evidence.json").get("records", []),
                          read_json(data / "football_epg_snapshot.json"), now)
    if review["status"] == "ok":
        comparison = fixture_comparison(payload, fixture, now, include_listings=True)
        provider = {"Timezone Football": {"status": "json_received", "fixture_comparison": comparison}}
        review["licensed_viewing_guide"] = licensed_viewing_guide(fixture.get("matches", []), provider, now)
        review["provider_comparison"] = comparison.get("status")
    return review


def main():
    now = datetime.now(timezone.utc)
    stamp = now.isoformat()
    findings, alerts = execution_report(now)
    write("iptv-execution.json", {"version": 1, "monitor": "iptv-execution",
                                 "as_of": stamp, "findings": findings, "alerts": alerts})
    review = read("football_event_review.json") or {}
    fixture = read("football_fixtures.json") or {}
    payload = {}
    context = read("football-status.json") or {}
    try:
        payload = fetch_provider()
        now = datetime.now(timezone.utc)
        current = refresh_review(fixture, payload, now)
        write("current_review.json", current)
        context["inline_review"] = current["status"]
        context["comparison"] = current.get("provider_comparison")
        if current.get("licensed_viewing_guide", {}).get("status") == "ok":
            review = current
            context["selected"] = "inline"
    except (OSError, TypeError, ValueError, KeyError, AttributeError) as exc:
        context["refresh_error"] = type(exc).__name__
    context.setdefault("selected", "cached_or_unavailable")

    guide = review.get("licensed_viewing_guide") or {}
    generated = guide.get("generated")
    fresh = False
    if timestamp(generated) and timestamp(review.get("checked_at")):
        age = now - timestamp(generated)
        fresh = (timedelta(0) <= age <= timedelta(hours=24) and
                 timedelta(0) <= now - timestamp(review["checked_at"]) <= timedelta(hours=2))
    findings = [
        {"key": f"timezone-football:{match['match_id']}",
         "fixture_id": match["match_id"],
         "evidence_url": match["source_url"],
         "country_listings": match["country_listings"],
         "status": "documented_lead", "playback_verified": False}
        for match in guide.get("matches", [])
    ] if fresh and guide.get("status") == "ok" else []
    report = {"version": 1, "monitor": "football", "as_of": stamp,
                            "provider_generated": generated, "findings": findings,
                            "status": "available" if fresh and guide.get("status") == "ok"
                            else "unavailable_or_stale"}
    path = Path(__file__).resolve().parents[1] / "data/monitoring/football.json"
    curated = json.loads(path.read_text())["findings"] if path.exists() else []
    supplement(report, now, fixture, curated, payload=payload)
    context["live_provider"] = report.get("fallback_status","unknown")
    context["provider_time"] = report.get("fallback_generated")
    context["usable_sources"] = report["by_source"]
    if not fresh and context["selected"] != "inline":
        context["selected"] = "fixture_and_curated" if report["findings"] else "unavailable"
    write("football-status.json", context)
    from fixture_guide import write_guide
    write_guide(path.parents[2], OUTPUT, fixture, curated, report, now)
    print("Football evidence:", report["by_source"], "fallback:", report.get("fallback_status"))
    write("football.json", report)


if __name__ == "__main__":
    main()
