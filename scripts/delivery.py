"""Prepare a validated static delivery directory from an authorized snapshot."""
import hashlib
import json
import re
from pathlib import Path
from playlist_guard import atomic_write, fingerprint
from probe_streams import eligible

ROOT=Path(__file__).resolve().parents[1]

def validate(m3u, permitted_hashes):
    lines=m3u.splitlines()
    if not lines or not (lines[0]=="#EXTM3U" or lines[0].startswith("#EXTM3U ")):
        raise ValueError("invalid header")
    body=lines[1:]
    if not body or len(body)%2:
        raise ValueError("empty or incomplete playlist")
    for info,url in zip(body[::2],body[1::2]):
        if not info.startswith("#EXTINF:") or not re.search(r'group-title="[^"]+"',info):
            raise ValueError("invalid entry")
        if hashlib.sha256(url.encode()).hexdigest() not in permitted_hashes:
            raise ValueError("unrecognized stream")
    return len(body)//2

def prepare(snapshot, approved, output):
    output=Path(output)
    allowed={tuple(fingerprint(r)) for r in approved if r.get("status")=="approved" and eligible(r)}
    entries={tuple(r) for r in snapshot.get("entries",[])}
    if not entries or not entries.issubset(allowed):
        raise ValueError("snapshot authorization mismatch")
    m3u=snapshot["m3u"]
    count=validate(m3u,{r[3] for r in entries})
    atomic_write(output/"global.m3u",m3u)
    return dict(status="ready",memberships=count,channels=len(entries),sha256=hashlib.sha256(m3u.encode()).hexdigest(),published=False)

def main():
    snapshot=ROOT/"data/playlist_snapshot.json"
    output=ROOT/"reports/delivery"
    if not snapshot.exists():
        (output/"global.m3u").unlink(missing_ok=True)
        report=dict(status="no_snapshot",published=False)
    else:
        approved=json.loads((ROOT/"config/approved_streams.json").read_text())["streams"]
        try:
            report=prepare(json.loads(snapshot.read_text()),approved,output)
        except ValueError:
            (output/"global.m3u").unlink(missing_ok=True)
            report=dict(status="validation_failed",published=False)
    atomic_write(ROOT/"reports/delivery_summary.json",json.dumps(report,indent=2)+"\n")
    print(json.dumps(report))
if __name__=="__main__":
    main()
