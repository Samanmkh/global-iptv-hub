"""Archive independent reports without modifying the curated monitoring inputs."""
import json
import sys
from datetime import datetime
from pathlib import Path


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def merge(history, directory, run_id, attempt):
    if history.get("version") != 1:
        raise ValueError("Unsupported history version")
    observation = f"{int(run_id)}:{int(attempt)}"
    summary = {"review": read(directory / "football-status.json")}
    for name in ("football", "iptv-execution"):
        report = read(directory / (name + ".json"))
        if report.get("monitor") != name or report.get("version") != 1:
            raise ValueError("Unexpected report format")
        if datetime.fromisoformat(report["as_of"]).tzinfo is None:
            raise ValueError("Missing time zone")
        summary[name] = {k: v for k, v in report.items() if k not in ("findings", "alerts")}
        for field in (("findings", "alerts") if name == "iptv-execution" else ("findings",)):
            records = report[field]
            if not isinstance(records, list):
                raise ValueError("Expected report array")
            bucket = history["records"].setdefault(name + "." + field, {})
            refs = {}
            for row in records:
                key = row["key"]
                if not isinstance(key, str) or not key.strip():
                    raise ValueError("Missing record key")
                versions = bucket.setdefault(key, [])
                if row not in versions:
                    versions.append(row)
                index = versions.index(row)
                if refs.setdefault(key, index) != index:
                    raise ValueError("Conflicting record in one report")
            summary[name][field] = refs
    if history["runs"].setdefault(observation, summary) != summary:
        raise ValueError("Conflicting report for archived run attempt")


def archive(path, directory, run_id, attempt):
    history = read(path) if path.exists() else {"version": 1, "runs": {}, "records": {}}
    merge(history, directory, run_id, attempt)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(history, indent=2, ensure_ascii=False, sort_keys=True) + "\n",
                   encoding="utf-8")
    tmp.replace(path)
    print("Archived attempts:", len(history["runs"]))
    for field, rows in history["records"].items():
        print(field, len(rows))


if __name__ == "__main__":
    archive(Path("data/monitoring/independent-history.json"), Path(sys.argv[1]),
            sys.argv[2], sys.argv[3])
