"""Fetch football-data.org fixtures and compute bounded match-relative review windows.
No stream discovery, probing or publication is performed by this module.
"""
import datetime as dt
import json
import os
import urllib.request
import urllib.parse
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT=Path(__file__).resolve().parents[1]
UTC=dt.timezone.utc
ISTANBUL=ZoneInfo("Europe/Istanbul")
BASE="https://api.football-data.org/v4/"
TARGETS={"CL":"UEFA Champions League","PL":"Premier League","PD":"La Liga",
         "SA":"Serie A","BL1":"Bundesliga","FL1":"Ligue 1","EL":"UEFA Europa League",
         "PPL":"Primeira Liga","DED":"Eredivisie","BSA":"Brasileirao","WC":"FIFA World Cup",
         "EC":"UEFA EURO","CLI":"Copa Libertadores"}
ACTIVE={"TIMED","SCHEDULED","IN_PLAY","PAUSED","EXTRA_TIME","PENALTY_SHOOTOUT"}
WINDOWS=(("pre_match",-30,30),("kickoff",5,20),("mid_match",45,20),("post_match",135,30))

def fetch(resource,token,params=None):
    url=BASE+resource+("?"+urllib.parse.urlencode(params) if params else "")
    req=urllib.request.Request(url,headers={"X-Auth-Token":token,"Accept":"application/json"})
    with urllib.request.urlopen(req,timeout=30) as response:
        raw=response.read(8_000_001)
    if len(raw)>8_000_000:
        raise ValueError("response too large")
    return json.loads(raw)

def normalize_matches(rows):
    result={}
    for row in rows:
        code=(row.get("competition") or {}).get("code")
        if code not in TARGETS or row.get("id") is None:
            continue
        try:
            kickoff=dt.datetime.fromisoformat(row["utcDate"].replace("Z","+00:00"))
            if kickoff.tzinfo is None:
                continue
            kickoff=kickoff.astimezone(UTC)
        except (KeyError,ValueError,TypeError):
            continue
        result[str(row["id"])]=dict(id=str(row["id"]),competition=TARGETS[code],code=code,
             kickoff_utc=kickoff.isoformat(),kickoff_istanbul=kickoff.astimezone(ISTANBUL).isoformat(),
             home=(row.get("homeTeam") or {}).get("name"),away=(row.get("awayTeam") or {}).get("name"),
             status=row.get("status"),provider="football-data.org",broadcast_verified=False,
             playback_verified=False)
    return sorted(result.values(),key=lambda x:(x["kickoff_utc"],x["id"]))

def due_windows(matches,now):
    out=[]
    for match in matches:
        status=match["status"]
        kickoff=dt.datetime.fromisoformat(match["kickoff_utc"])
        if status not in ACTIVE and status!="FINISHED":
            continue
        for phase,offset,grace in WINDOWS:
            if status=="FINISHED" and phase!="post_match":
                continue
            if phase=="post_match" and status!="FINISHED":
                continue
            start=kickoff+dt.timedelta(minutes=offset)
            if start<=now<start+dt.timedelta(minutes=grace):
                out.append(dict(event_key=match["id"]+":"+match["kickoff_utc"]+":"+phase,
                    match_id=match["id"],phase=phase,due_utc=start.isoformat(),
                    expires_utc=(start+dt.timedelta(minutes=grace)).isoformat(),
                    action="review_broadcaster_evidence",completed=False))
    return out

def review_agenda(matches, now, horizon_hours=24):
    """Upcoming review deadlines; not executed tasks or verified broadcasts."""
    end=now+dt.timedelta(hours=horizon_hours)
    out=[]
    for match in matches:
        if match["status"] not in ACTIVE:
            continue
        kickoff=dt.datetime.fromisoformat(match["kickoff_utc"])
        for phase,offset,grace in WINDOWS:
            start=kickoff+dt.timedelta(minutes=offset)
            expires=start+dt.timedelta(minutes=grace)
            if expires<=now or start>=end:
                continue
            out.append(dict(event_key=match["id"]+":"+match["kickoff_utc"]+":"+phase,
                match_id=match["id"],competition=match["competition"],phase=phase,
                due_utc=start.isoformat(),expires_utc=expires.isoformat(),
                state="conditional_on_finished" if phase=="post_match" else "due" if start<=now else "upcoming",
                completed=False))
    return sorted(out,key=lambda r:(r["due_utc"],r["event_key"]))

def competition_coverage(targets, mapped_primary, matches, supplemental=None):
    """Distinguish mapping from observed fixtures; absence is not lack of entitlement."""
    from collections import Counter
    counts=Counter(m["competition"] for m in matches)
    supplemental=supplemental or {}
    from api_football_fixtures import TARGETS as SUPPLEMENTAL_TARGETS
    mapped_secondary=set(SUPPLEMENTAL_TARGETS.values())
    return [dict(competition=name,primary_mapping_available=name in mapped_primary,
                 supplemental_mapping_defined=name in mapped_secondary,
                 observation_state="fixtures_observed" if counts[name] else "no_fixtures_observed" if name in mapped_primary else "supplemental_incomplete" if name in mapped_secondary and supplemental.get("status")!="ok" else "no_fixtures_observed" if name in mapped_secondary else "mapping_missing",
                 observed_fixtures=counts[name],
                 observed_providers=sorted({m["provider"] for m in matches if m["competition"]==name}),
                 broadcast_verified=False) for name in targets]

def broadcaster_review(matches, windows, sources):
    """Competition references only; never imply a fixture is confirmed on a channel."""
    by_id={m["id"]:m for m in matches}
    out=[]
    for window in windows:
        match=by_id[window["match_id"]]
        references=[{"name":r["name"],"url":r["url"],"kind":r["kind"]}
                    for r in sources if r.get("competition")==match["competition"] or match["competition"] in r.get("competitions",[])]
        out.append(dict(event_key=window["event_key"],match_id=match["id"],
                        competition=match["competition"],home=match["home"],away=match["away"],
                        kickoff_istanbul=match["kickoff_istanbul"],phase=window["phase"],
                        references=references,broadcast_verified=False,playback_verified=False))
    return out

def main():
    token=os.environ.get("FOOTBALL_DATA_API_TOKEN")
    if not token:
        raise SystemExit("FOOTBALL_DATA_API_TOKEN missing")
    now=dt.datetime.now(UTC)
    competitions=fetch("competitions",token)["competitions"]
    available={c.get("code") for c in competitions}
    codes=sorted(set(TARGETS)&available)
    if not codes:
        raise SystemExit("No mapped competitions returned by provider")
    date_from=(now-dt.timedelta(days=1)).date().isoformat()
    date_to=(now+dt.timedelta(days=3)).date().isoformat()
    data=fetch("matches",token,dict(dateFrom=date_from,dateTo=date_to,competitions=",".join(codes)))
    matches=normalize_matches(data["matches"])
    config=json.loads((ROOT/"config/football_discovery.json").read_text())
    report=dict(provider="football-data.org",checked_at=now.isoformat(),date_from=date_from,
       date_to_exclusive=date_to,target_count=len(config["competitions"]),
       mapped_available=[TARGETS[c] for c in codes],
       not_confirmed=sorted(set(config["competitions"])-{TARGETS[c] for c in codes}),
       matches=matches,due_windows=due_windows(matches,now),
       note="Schedule metadata only. Status may be delayed. Windows are pending review, not executed tests.")
    supplemental_key=os.environ.get("API_FOOTBALL_KEY")
    if supplemental_key:
        from api_football_fixtures import collect, ProviderResponseError
        try:
            extra, supplemental=collect(supplemental_key,now,include_tomorrow=config.get('supplemental_include_tomorrow',False))
            # Avoid cross-provider duplicates by using the primary provider for its confirmed competitions.
            primary=set(report["mapped_available"])
            extra=[m for m in extra if m["competition"] not in primary]
            matches.extend(extra)
            report["matches"]=sorted(matches,key=lambda m:(m["kickoff_utc"],m["id"]))
            report["due_windows"]=due_windows(matches,now)
            supplemental["added_matches"]=len(extra)
            report["supplemental"]=supplemental
        except ProviderResponseError as exc:
            # The adapter supplies fixed error categories, never raw response text.
            report["supplemental"] = {"status": "error", "error": type(exc).__name__,
                                      "reason": exc.reason, "details": exc.details}
        except Exception as exc:
            report["supplemental"]={"status":"error","error":type(exc).__name__}
    else:
        report["supplemental"]={"status":"missing_secret"}
    print(json.dumps({"supplemental":report["supplemental"]}))
    report["broadcaster_review"]=broadcaster_review(matches,report["due_windows"],config["sources"])
    report["review_agenda"]=review_agenda(matches,now)
    report["competition_coverage"]=competition_coverage(config["competitions"],report["mapped_available"],matches,report["supplemental"])
    print(json.dumps({"review_agenda_count":len(report["review_agenda"]),"competition_coverage":report["competition_coverage"]}))
    from football_evidence import schedule_evidence, fresh_inventory, review_candidates
    evidence_path=ROOT/"data/football_schedule_evidence.json"
    inventory_path=ROOT/"data/football_channel_snapshot.json"
    records=json.loads(evidence_path.read_text())["records"] if evidence_path.exists() else []
    inventory=fresh_inventory(json.loads(inventory_path.read_text()),now) if inventory_path.exists() else []
    report["schedule_evidence"]=schedule_evidence(matches,records,inventory,now)
    from football_epg import proposals
    epg_path=ROOT/"data/football_epg_snapshot.json"
    epg=json.loads(epg_path.read_text()) if epg_path.exists() else {}
    report["epg_match_proposals"]=proposals(matches,epg.get("programmes",[]) if epg.get("version")==1 else [],now)
    report["football_content_policy"]={"outside_target_match":"football_replays_and_programmes_allowed","during_target_match":"prioritize_exact_live_fixture","epg_proposals_are_not_live_verification":True}
    print(json.dumps({"epg_match_proposals":report["epg_match_proposals"]["total"]}))
    report["evidence_inventory_available"]=bool(inventory)
    report["review_queue"]=review_candidates(matches,report["due_windows"],report["schedule_evidence"],bool(inventory))
    print(json.dumps({"review_queue_total":report["review_queue"]["total"],"review_queue_deferred":report["review_queue"]["deferred"]}))
    print(json.dumps({"reviewed_schedule_records":len(report["schedule_evidence"]),"evidence_inventory_available":report["evidence_inventory_available"]}))
    path=ROOT/"reports/football_fixtures.json"
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    print(json.dumps(dict(matches=len(matches),due_windows=len(report["due_windows"]),
       mapped_available=report["mapped_available"],not_confirmed=report["not_confirmed"])))

if __name__=="__main__":
    main()
