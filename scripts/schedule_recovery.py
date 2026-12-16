"""Check UTC slots after their grace period. No state writes or credentials in reports."""
import json
import os
import subprocess
from datetime import datetime, timezone

# period, anchor, grace and minimum interval between launches (minutes).
# Leave room for the existing external scheduler before dispatching heavy work.
SLOTS = {
    "football-fixtures": (60, 12, 38, 45),
    "broadcast-provider-trial": (480, 45, 30, 240),
    "football-event-review": (15, 4, 5, 14),
    "independent-iptv-monitoring": (60, 53, 12, 55),
    "probe_streams": (120, 83, 45, 100),
    "vod_refresh": (360, 37, 45, 300),
}


def due(key, runs, now):
    period, anchor, grace, cooldown = SLOTS[key]
    minute = int(now.timestamp() // 60) - grace
    slot = minute - (minute - anchor) % period
    if any(r["status"] != "completed" for r in runs):
        return "active"
    if not runs:
        return "unknown"
    last = max(int(datetime.fromisoformat(r["created_at"]).timestamp() // 60) for r in runs)
    if last >= slot:
        return "covered"
    if int(now.timestamp() // 60) - last < cooldown:
        return "cooldown"
    return "dispatch"


def api(path, *args, input=None):
    url = 'repos/' + os.environ["GITHUB_REPOSITORY"] + '/actions/workflows/' + path
    return subprocess.check_output(["gh", "api", url, *args], text=True, input=input, timeout=20)


def main():
    now = datetime.now(timezone.utc)
    states = {}
    failed = []
    for key in SLOTS:
        try:
            path = key + ".yml"
            runs = json.loads(api(path + "/runs?branch=main&per_page=20"))["workflow_runs"]
            state = due(key, runs, now)
            if state == "dispatch":
                if key in ("football-event-review", "independent-iptv-monitoring") and states.get("football-fixtures") in ("dispatch", "active"):
                    state = "await-fixtures"
                elif key == "vod_refresh" and states.get("probe_streams") in ("dispatch", "active"):
                    state = "await-writer"
                elif json.loads(api(path))["state"] != "active":
                    state = "disabled"
                else:
                    body = {"ref": "main"}
                    if key == "probe_streams":
                        body["inputs"] = {"limit": "100"}
                    api(path + "/dispatches", "--method", "POST", "--input", "-",
                        input=json.dumps(body))
            states[key] = state
            print(key, state, runs[0]["id"] if runs else "no history", flush=True)
            if state in ("unknown", "disabled"):
                failed.append(key)
        except (subprocess.SubprocessError, ValueError, KeyError) as exc:
            print(key, type(exc).__name__)
            failed.append(key)
    if failed:
        raise SystemExit("Could not check or recover " + ", ".join(failed))


if __name__ == "__main__":
    main()
