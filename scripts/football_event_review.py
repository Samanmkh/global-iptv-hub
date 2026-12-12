"""Metadata-only event review using a recent fixture report; no network or playback."""
import datetime as dt
import json
from pathlib import Path
from football_fixtures import due_windows, review_agenda
from football_evidence import timestamp, schedule_evidence, fresh_inventory, review_candidates
from football_epg import proposals

ROOT=Path(__file__).resolve().parents[1]

def build_review(cached, inventory_snapshot, records, epg_snapshot, now):
    checked=timestamp(cached.get("checked_at"))
    if not checked or checked>now or now-checked>dt.timedelta(hours=2):
        return dict(status="fixture_cache_stale_or_missing",checked_at=now.isoformat(),
                    api_requests=0,review_queue={"tasks":[],"total":0,"deferred":0})
    matches=cached.get("matches",[])
    windows=due_windows(matches,now)
    inventory=fresh_inventory(inventory_snapshot,now)
    evidence=schedule_evidence(matches,records,inventory,now)
    epg=proposals(matches,epg_snapshot.get("programmes",[]) if epg_snapshot.get("version")==1 else [],now)
    queue=review_candidates(matches,windows,evidence,bool(inventory))
    for task in queue["tasks"]:
        task["epg_review_proposals"]=[p for p in epg["proposals"] if p["match_id"]==task["match_id"]]
        if task["state"]=="schedule_missing" and task["epg_review_proposals"]:
            task["state"]="epg_schedule_review_required"
    return dict(status="ok",checked_at=now.isoformat(),fixture_checked_at=checked.isoformat(),
        api_requests=0,fixture_count=len(matches),inventory_available=bool(inventory),
        due_windows=windows,review_agenda=review_agenda(matches,now),
        review_queue=queue,epg_match_proposals=epg,reviewed_schedule_evidence=evidence,
        note="Pending metadata review only; no match playback or commentary verification performed.")

def observation_audit(reference, matches, epg, evidence):
    """Compare owner observations with metadata only, never promote playback."""
    fixture=reference.get("fixture",{})
    from football_epg import normalized
    def team(value):
        name=normalized(value)
        return name[:-3] if name.endswith(" fc") else name
    candidates=[m for m in matches if team(m.get("home"))==team(fixture.get("home"))
        and team(m.get("away"))==team(fixture.get("away"))
        and normalized(m.get("competition"))==normalized(fixture.get("competition"))
        and str(m.get("kickoff_istanbul",""))[:10]==reference.get("date")]
    match_id=candidates[0]["id"] if len(candidates)==1 else None
    return dict(date=reference.get("date"),fixture=fixture,
        observed_options=len(reference.get("observations",[])),
        fixture_state="matched" if match_id is not None else ("ambiguous" if candidates else "not_found_in_cache"),
        match_id=match_id,
        epg_proposal_count=sum(p.get("match_id")==match_id for p in epg.get("proposals",[])) if match_id is not None else 0,
        reviewed_schedule_count=sum(p.get("match_id")==match_id for p in evidence) if match_id is not None else 0,
        project_playback_verified=False,commentary_verified=False,
        note="Owner subscription observations are reference data only; counts do not establish broadcaster overlap.")

def read_json(path):
    try:
        value=json.loads(path.read_text())
        return value if isinstance(value,dict) else {}
    except (OSError,ValueError):
        return {}

def main():
    report=build_review(read_json(ROOT/"reports/football_fixtures.json"),
        read_json(ROOT/"data/football_channel_snapshot.json"),
        read_json(ROOT/"data/football_schedule_evidence.json").get("records",[]),
        read_json(ROOT/"data/football_epg_snapshot.json"),dt.datetime.now(dt.timezone.utc))
    reference=read_json(ROOT/"data/football_owner_observations_2026-12-12.json")
    cached=read_json(ROOT/"reports/football_fixtures.json")
    now=dt.datetime.now(dt.timezone.utc)
    if report["status"]=="ok" and reference:
        inventory=fresh_inventory(read_json(ROOT/"data/football_channel_snapshot.json"),now)
        evidence=schedule_evidence(cached.get("matches",[]),read_json(ROOT/"data/football_schedule_evidence.json").get("records",[]),inventory,now)
        report["owner_observation_audit"]=observation_audit(reference,cached.get("matches",[]),report["epg_match_proposals"],evidence)
    path=ROOT/"reports/football_event_review.json"
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps(dict(status=report["status"],api_requests=0,due=report["review_queue"]["total"])))

if __name__=="__main__":
    main()
