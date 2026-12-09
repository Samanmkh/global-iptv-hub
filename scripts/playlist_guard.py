"""Persistent, atomic last-known-good snapshot; never retain revoked URLs."""
import hashlib
import json
import os
import tempfile
from pathlib import Path
from datetime import datetime, timezone

def identity(row):
    return (row["channel_id"],row.get("feed_id") or "")

def fingerprint(row):
    return [row["id"],row["channel_id"],row.get("feed_id") or "",hashlib.sha256(row["url"].encode()).hexdigest()]

def atomic_write(path, data):
    path=Path(path)
    path.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False,mode="w",encoding="utf-8") as f:
        tmp=Path(f.name)
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    try:
        os.replace(tmp,path)
    finally:
        tmp.unlink(missing_ok=True)

def decide(selected, approved, previous, source_errors=0, min_retention=0.8):
    authorized={tuple(fingerprint(r)) for r in approved}
    prior=previous.get("entries",[]) if previous else []
    if any(tuple(p) not in authorized for p in prior):
        # Revoked permission takes precedence over continuity.
        return "withdraw" if not selected else "replace_after_revocation"
    if not selected:
        return "retain_stale" if prior else "no_snapshot"
    if prior:
        old={(p[1],p[2]) for p in prior}
        new={identity(r) for r in selected}
        if source_errors or len(old & new)/len(old)<min_retention:
            return "retain_stale"
    elif source_errors:
        return "no_snapshot"
    return "replace"

def save_snapshot(path, selected, approved, render, source_errors=0):
    path=Path(path)
    previous=json.loads(path.read_text()) if path.exists() else {}
    action=decide(selected,approved,previous,source_errors)
    if action in ("replace","replace_after_revocation"):
        snapshot=dict(entries=[fingerprint(r) for r in selected],m3u=render(selected),
            checked_at=datetime.now(timezone.utc).isoformat())
        atomic_write(path,json.dumps(snapshot,ensure_ascii=False)+"\n")
    elif action=="withdraw":
        path.unlink(missing_ok=True)
    return dict(action=action,stale=action=="retain_stale",snapshot_exists=path.exists())
