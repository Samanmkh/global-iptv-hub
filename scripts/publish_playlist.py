"""Synchronize the fixed delivery path; never publish unvalidated stream rows."""
import json
from pathlib import Path
from playlist_guard import atomic_write
from delivery import prepare

ROOT=Path(__file__).resolve().parents[1]

def sync(snapshot, approved, target, fallback):
    target=Path(target)
    if snapshot is None:
        if target.exists() and target.read_text()==fallback:
            return "retain_test_pilot"
        atomic_write(target,fallback)
        return "restore_test_pilot"
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        try:
            prepare(snapshot,approved,tmp)
        except ValueError:
            atomic_write(target,fallback)
            return "restore_test_pilot_invalid_snapshot"
        candidate=(Path(tmp)/"global.m3u").read_text()
        if target.exists() and target.read_text()==candidate:
            return "unchanged"
        atomic_write(target,candidate)
        return "updated"

def main():
    path=ROOT/"data/playlist_snapshot.json"
    snapshot=json.loads(path.read_text()) if path.exists() else None
    approved=json.loads((ROOT/"config/approved_streams.json").read_text())["streams"]
    fallback=(ROOT/"config/test_pilot.m3u").read_text()
    action=sync(snapshot,approved,ROOT/"global.m3u",fallback)
    print(json.dumps(dict(delivery_action=action,public_path="global.m3u")))
if __name__=="__main__":
    main()
