"""Reviewed schedule evidence only; never infers actual playback or access rights."""
from datetime import datetime, timedelta
from urllib.parse import urlsplit

def timestamp(value):
    try:
        result=datetime.fromisoformat(value.replace("Z","+00:00"))
        return result if result.tzinfo is not None else None
    except (AttributeError,ValueError,TypeError):
        return None

def inventory_snapshot(inventory, eligible, latest, stable, now):
    """Persist counts only, never URLs, hashes, tokens or provider identifiers."""
    grouped={}
    for row in inventory:
        cid=row.get("channel_id")
        if not isinstance(cid,str) or not cid:
            continue
        grouped.setdefault(cid,set()).update(row.get("streams") or {})
    rows=[]
    for cid, hashes in sorted(grouped.items()):
        screened=hashes&eligible
        rows.append(dict(channel_id=cid,candidate_count=len(hashes),
            eligible_count=len(screened),latest_short_success=len(screened&latest),
            latest_stable_success=len(screened&latest&stable)))
    return dict(version=1,checked_at=now.isoformat(),channels=rows)

def fresh_inventory(snapshot, now):
    checked=timestamp(snapshot.get("checked_at"))
    if snapshot.get("version")!=1 or not checked or checked>now or now-checked>timedelta(hours=6):
        return []
    return snapshot.get("channels",[])

def schedule_evidence(matches, records, inventory, now):
    by_id={m["id"]:m for m in matches}
    channels={}
    for item in inventory:
        cid=item.get("channel_id")
        if cid:
            channels.setdefault(cid,[]).append(item)
    result=[]
    for record in records:
        match=by_id.get(record.get("match_id"))
        if not match:
            continue
        kickoff=timestamp(match.get("kickoff_utc"))
        recorded=timestamp(record.get("kickoff_utc"))
        checked=timestamp(record.get("checked_at"))
        if not kickoff or recorded!=kickoff or not checked or checked>now or now-checked>timedelta(hours=48):
            continue
        if match.get("status") in {"CANCELLED","POSTPONED","SUSPENDED","ABANDONED"}:
            continue
        if record.get("competition")!=match.get("competition") or record.get("home")!=match.get("home") or record.get("away")!=match.get("away"):
            continue
        if record.get("kind")!="official_fixture_schedule" or record.get("programme_type")!="live" or record.get("reviewed") is not True:
            continue
        try:
            url=urlsplit(record.get("source_url",""))
            if url.scheme!="https" or not url.hostname or url.username or url.password:
                continue
        except ValueError:
            continue
        cid=record.get("channel_id")
        if not isinstance(cid,str) or not cid or not record.get("territory"):
            continue
        rows=channels.get(cid,[])
        result.append(dict(match_id=match["id"],kickoff_utc=match["kickoff_utc"],
            channel_id=cid,territory=record["territory"],schedule_evidence_reviewed=True,
            channel_catalogued=bool(rows),candidate_hashes=sum(row.get("candidate_count",0) for row in rows) if rows and all("candidate_count" in row for row in rows) else len({h for row in rows for h in row.get("streams",{})}),
            eligible_candidates=sum(row.get("eligible_count",0) for row in rows),
            latest_short_success=sum(row.get("latest_short_success",0) for row in rows),
            latest_stable_success=sum(row.get("latest_stable_success",0) for row in rows),
            commentary_metadata=record.get("commentary_language"),commentary_verified=False,
            broadcast_verified=False,playback_verified=False,access_verified=False))
    return result
