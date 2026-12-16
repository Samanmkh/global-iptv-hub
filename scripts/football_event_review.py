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

def unmapped_schedule_leads(matches, leads, now):
    """Surface exact-fixture metadata leads; never promote them to evidence."""
    by_id={m["id"]:m for m in matches}
    rows=[]
    seen=set()
    for lead in leads:
        match=by_id.get(lead.get("match_id"))
        if not match or match.get("status") in {"CANCELLED","POSTPONED","SUSPENDED","ABANDONED"}:
            continue
        kickoff=timestamp(match.get("kickoff_utc"))
        checked=timestamp(lead.get("checked_at"))
        if not kickoff or timestamp(lead.get("kickoff_utc"))!=kickoff or not checked or checked>now or now-checked>dt.timedelta(hours=48):
            continue
        if any(lead.get(k)!=match.get(k) for k in ("home","away","competition")):
            continue
        label,territory=lead.get("label"),lead.get("territory")
        if not isinstance(label,str) or not label.strip() or not isinstance(territory,str) or not territory.strip():
            continue
        key=(match["id"],label,territory)
        if key in seen:
            continue
        seen.add(key)
        rows.append(dict(match_id=match["id"],label=label,territory=territory,
            mapping_state="unmapped",schedule_evidence_reviewed=False,
            playback_verified=False,access_verified=False,commentary_verified=False))
    return rows[:100]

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

def licensed_viewing_guide(matches, cached, now):
    """Attributed schedule information only, isolated from stream candidate selection."""
    from urllib.parse import urlsplit
    provider=cached.get("Timezone Football",{})
    comparison=provider.get("fixture_comparison",{})
    generated=timestamp(comparison.get("provider_generated"))
    if provider.get("status")!="json_received" or comparison.get("status")!="ok" or not generated or generated>now or now-generated>dt.timedelta(hours=24):
        return dict(status="unavailable_or_stale",source="Timezone Football",matches=[])
    by_id={m["id"]:m for m in matches}
    rows=[]
    for item in comparison.get("matches",[]):
        match=by_id.get(item.get("match_id"))
        if not match or match.get("status") in {"CANCELLED","POSTPONED","SUSPENDED","ABANDONED"}:
            continue
        if any(item.get(k)!=match.get(k) for k in ("competition","home","away","kickoff_utc")):
            continue
        try:
            url=urlsplit(item.get("source_url",""))
        except ValueError:
            continue
        if url.scheme!="https" or url.netloc!="timezone.football" or "/match/" not in url.path:
            continue
        listings=item.get("country_listings")
        if not isinstance(listings,dict) or not listings:
            continue
        rows.append(dict(match_id=match["id"],source="Timezone Football",source_url=item["source_url"],
                         country_listings=listings,schedule_verified=False,access_verified=False,
                         playback_verified=False,commentary_verified=False))
    return dict(status="ok",source="Timezone Football",generated=generated.isoformat(),matches=rows,
                note="Licensed broadcaster information only; confirm with broadcaster. Not used for stream discovery, probing or playlist selection.")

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
    registry=read_json(ROOT/"data/football_schedule_evidence.json")
    reference=read_json(ROOT/"data/football_owner_observations_2026-12-12.json")
    cached=read_json(ROOT/"reports/football_fixtures.json")
    now=dt.datetime.now(dt.timezone.utc)
    from monitor_football import espn_leads
    report["espn_leads"] = espn_leads(cached, now)
    print("Fresh ESPN broadcast leads:", len(report["espn_leads"]))
    if report["status"]=="ok":
        report["licensed_viewing_guide"]=licensed_viewing_guide(cached.get("matches",[]),
            read_json(ROOT/"reports/broadcast_provider_trial.json"),now)
        leads=unmapped_schedule_leads(cached.get("matches",[]),registry.get("unmapped",[]),now)
        report["unmapped_schedule_leads"]=leads
        for task in report["review_queue"]["tasks"]:
            task["unmapped_schedule_leads"]=[x for x in leads if x["match_id"]==task["match_id"]]
            if task["state"]=="schedule_missing" and task["unmapped_schedule_leads"]:
                task["state"]="channel_mapping_review_required"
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
