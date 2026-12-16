"""One-shot public schedule API schema check; no playback, raw data retention or credentials."""
import json
import urllib.request
import urllib.error
from pathlib import Path

PROVIDERS = {
    "Timezone Football": "https://timezone.football/api/v1/watch.json",
    "Live2Sport": "https://live2sport.com/api/v1/matches",
}
MAX_BYTES = 4 * 1024 * 1024

# Explicit competition-scoped club aliases reviewed against trial artifact 16640943082.
TEAM_ALIASES = {
    "serie a": {
        "bologna fc 1909": "bologna",
        "ss lazio": "lazio",
        "as roma": "roma",
        "internazionale milano": "inter",
        "parma calcio 1913": "parma",
        "acf fiorentina": "fiorentina",
        "ssc napoli": "napoli",
        "ac milan": "milan",
        "atalanta bc": "atalanta",
        "genoa cfc": "genoa",
        "ac monza": "monza"
    },
    "ligue 1": {
        "ogc nice": "nice",
        "racing club de lens": "rc lens",
        "rc strasbourg alsace": "strasbourg",
        "stade brestois 29": "brest",
        "es troyes ac": "troyes",
        "le havre ac": "le havre",
        "lille osc": "lille",
        "stade rennais fc 1901": "stade rennais",
        "as monaco": "monaco",
        "olympique lyonnais": "olympique lyon",
        "olympique de marseille": "marseille"
    },
    "la liga": {
        "real betis balompie": "real betis",
        "real racing club de santander": "santander",
        "club atletico de madrid": "atleti",
        "valencia cf": "valencia",
        "rc deportivo la coruna": "deportivo",
        "athletic club": "athletic",
        "real sociedad de futbol": "real sociedad",
        "getafe cf": "getafe",
        "real madrid cf": "real madrid",
        "ca osasuna": "osasuna",
        "rcd espanyol de barcelona": "espanyol",
        "rc celta de vigo": "celta"
    },
    "premier league": {
        "sunderland afc": "sunderland",
        "nottingham forest": "nottingham",
        "brighton hove albion": "brighton hove",
        "afc bournemouth": "bournemouth",
        "hull city afc": "hull city",
        "tottenham hotspur": "tottenham"
    },
    "bundesliga": {
        "1 fsv mainz 05": "mainz",
        "sc freiburg": "freiburg",
        "tsg 1899 hoffenheim": "hoffenheim",
        "bayern": "bayern munich",
        "sv werder bremen": "bremen",
        "bayer 04 leverkusen": "leverkusen"
    }
}

def shape(value, depth=0):
    if depth >= 4:
        return type(value).__name__
    if isinstance(value, dict):
        return {str(k)[:80]: shape(v, depth+1) for k,v in list(value.items())[:30]}
    if isinstance(value, list):
        return {"count":len(value),"sample_schema":shape(value[0],depth+1) if value else None}
    return type(value).__name__

def coverage(data, targets):
    from collections import Counter
    def norm(s):
        return " ".join(str(s or "").casefold().split())
    targets_by_name={norm(x):x for x in targets}
    competitions={c.get("slug"):c.get("name") for c in data.get("competitions",[])
                  if isinstance(c,dict) and isinstance(c.get("slug"),str)}
    rows=[m for m in data.get("matches",[]) if isinstance(m,dict)]
    groups={}
    countries=Counter()
    statuses=Counter()
    for m in rows:
        raw=m.get("competition")
        name=competitions.get(raw,raw) if isinstance(raw,str) else ""
        name=str(name or "unknown")
        g=groups.setdefault(name,{"matches":0,"with_tv":0,"country_listings":0,"target_exact":norm(name) in targets_by_name})
        g["matches"]+=1
        tv=m.get("tv")
        keys=[k for k,v in tv.items() if isinstance(k,str) and isinstance(v,str) and v.strip()] if isinstance(tv,dict) else []
        g["with_tv"]+=bool(keys)
        g["country_listings"]+=len(keys)
        countries.update(keys)
        statuses.update([str(m.get("status") or "unknown")])
    return {"source":"Timezone Football","source_url":PROVIDERS["Timezone Football"],
            "generated":data.get("generated"),"matches":len(rows),
            "with_tv":sum(g["with_tv"] for g in groups.values()),
            "competitions":groups,"countries_with_nonempty_tv":dict(countries),
            "statuses":dict(statuses),
            "exact_target_overlap":sorted(targets_by_name[norm(k)] for k in groups if norm(k) in targets_by_name),
            "target_count":len(targets),"note":"Nonempty TV fields only; not verified live, distinct broadcaster counts, audio language, rights or playback. Exact competition names only."}

def fixture_comparison(data, cached, now, include_listings=False):
    import datetime as dt
    from football_evidence import timestamp
    from football_epg import normalized
    import unicodedata
    from collections import Counter
    checked=timestamp(cached.get("checked_at"))
    generated=timestamp(data.get("generated"))
    if not checked or checked>now or now-checked>dt.timedelta(hours=2):
        return {"status":"fixture_cache_missing_or_stale"}
    if not generated or generated>now or now-generated>dt.timedelta(hours=24):
        return {"status":"provider_timestamp_missing_or_stale"}
    def team(value):
        if not isinstance(value,str):
            return ""
        name=normalized("".join(ch for ch in unicodedata.normalize("NFKD",value) if not unicodedata.combining(ch)))
        words=name.split()
        if words and words[0]=="fc":
            words=words[1:]
        if words and words[-1]=="fc":
            words=words[:-1]
        name=" ".join(words)
        aliases={"man city":"manchester city","man utd":"manchester united",
                 "man united":"manchester united","bayern munchen":"bayern munich",
                 "bayern munich":"bayern munich","psg":"paris saint germain"}
        return aliases.get(name,name)
    competitions={c.get("slug"):c.get("name") for c in data.get("competitions",[])
                  if isinstance(c,dict) and isinstance(c.get("slug"),str)}
    def key(m, external=False):
        comp=m.get("competition")
        if external and isinstance(comp,str):
            comp=competitions.get(comp,comp)
        kickoff=timestamp(m.get("kickoff" if external else "kickoff_utc"))
        home,away=team(m.get("home")),team(m.get("away"))
        if not kickoff or not home or not away or home==away or not isinstance(comp,str):
            return None
        competition=normalized(comp)
        aliases=TEAM_ALIASES.get(competition,{})
        home,away=aliases.get(home,home),aliases.get(away,away)
        if home==away:
            return None
        return (competition,home,away,kickoff)
    primary={}
    for m in cached.get("matches",[]):
        k=key(m)
        if k and m.get("status") not in {"CANCELLED","POSTPONED","SUSPENDED","ABANDONED"}:
            primary.setdefault(k,[]).append(m)
    external={}
    invalid=0
    for m in data.get("matches",[]):
        if not isinstance(m,dict):
            invalid+=1
            continue
        k=key(m,True)
        if not k or str(m.get("status","")).upper() in {"CANCELLED","POSTPONED","SUSPENDED","ABANDONED"}:
            invalid+=1
            continue
        external.setdefault(k,[]).append(m)
    matched=[]
    ambiguous=0
    unmatched=0
    reasons=Counter()
    diagnostics=[]
    for k,rows in external.items():
        candidates=primary.get(k,[])
        if len(rows)!=1 or len(candidates)>1:
            ambiguous+=len(rows)
            continue
        if not candidates:
            unmatched+=1
            same_comp=[pk for pk in primary if pk[0]==k[0]]
            same_day=[pk for pk in same_comp if pk[3].date()==k[3].date()]
            same_time=[pk for pk in same_day if pk[3]==k[3]]
            same_teams=[pk for pk in same_comp if pk[1:3]==k[1:3]]
            reason=("competition_absent" if not same_comp else
                    "kickoff_differs" if same_teams else
                    "no_fixture_on_date" if not same_day else
                    "team_names_or_fixture_differ" if same_time else "no_exact_kickoff")
            reasons[reason]+=1
            if len(diagnostics)<40:
                diagnostics.append(dict(competition=k[0],home=k[1],away=k[2],
                    kickoff=k[3].isoformat(),reason=reason,
                    same_kickoff_teams=[dict(home=pk[1],away=pk[2]) for pk in same_time[:8]],
                    same_teams_kickoffs=[pk[3].isoformat() for pk in same_teams[:8]]))
            continue
        tv=rows[0].get("tv")
        count=sum(isinstance(v,str) and bool(v.strip()) for v in tv.values()) if isinstance(tv,dict) else 0
        item={"match_id":candidates[0]["id"],"country_listing_count":count,
              "schedule_verified":False,"playback_verified":False}
        if include_listings:
            from urllib.parse import urljoin,urlsplit
            raw=rows[0].get("url")
            url=urljoin("https://timezone.football/",raw) if isinstance(raw,str) else ""
            parsed=urlsplit(url)
            if parsed.scheme=="https" and parsed.netloc=="timezone.football" and "/match/" in parsed.path:
                item.update(competition=candidates[0]["competition"],home=candidates[0]["home"],
                    away=candidates[0]["away"],kickoff_utc=candidates[0]["kickoff_utc"],
                    source_url="https://timezone.football"+parsed.path,
                    country_listings={k.upper():v.strip()[:240] for k,v in tv.items()
                        if isinstance(k,str) and len(k)==2 and k.isascii() and k.isalpha()
                        and isinstance(v,str) and v.strip() and "://" not in v} if isinstance(tv,dict) else {},
                    access_verified=False,commentary_verified=False)
        matched.append(item)
    return {"status":"ok","provider_age_hours":round((now-generated).total_seconds()/3600,2),
            "provider_generated":generated.isoformat(),"primary_fixture_count":sum(map(len,primary.values())),"matched":len(matched),
            "matched_with_tv":sum(x["country_listing_count"]>0 for x in matched),
            "unmatched_external":unmatched,"ambiguous_external":ambiguous,"invalid_external":invalid,
            "matches":matched,"unmatched_reasons":dict(reasons),"unmatched_diagnostics":diagnostics,"note":"Exact competition, canonical team names and UTC kickoff only. Limited explicit aliases; diagnostic candidates are not matches. No broadcaster accuracy or access verified."}

def inspect(url, targets=None, cached=None):
    try:
        req=urllib.request.Request(url,headers={"Cache-Control":"no-cache","Accept":"application/json","User-Agent":"Global-IPTV-Hub-schedule-metadata-trial/1.0"})
        with urllib.request.urlopen(req,timeout=20) as response:
            body=response.read(MAX_BYTES+1)
            status=response.status
        if len(body)>MAX_BYTES:
            return {"status":"size_limit","http_status":status}
        data=json.loads(body)
        result={"status":"json_received","http_status":status,"bytes":len(body),"schema":shape(data)}
        if targets is not None and isinstance(data,dict):
            result["coverage"]=coverage(data,targets)
            import datetime as dt
            result["fixture_comparison"]=fixture_comparison(data,cached or {},dt.datetime.now(dt.timezone.utc),include_listings=True)
        return result
    except urllib.error.HTTPError as exc:
        return {"status":"http_error","http_status":exc.code}
    except (ValueError, OSError) as exc:
        return {"status":"unavailable","error_type":type(exc).__name__}

def main():
    targets=json.loads(Path("config/football_discovery.json").read_text())["competitions"]
    try:
        cached=json.loads(Path("reports/football_fixtures.json").read_text())
    except (OSError,ValueError):
        cached={}
    report={"Timezone Football":inspect(PROVIDERS["Timezone Football"],targets,cached)}
    state = report["Timezone Football"].get("fixture_comparison",{}).get("status","unavailable")
    print("Broadcast comparison:",state)
    if state != "ok":
        print("::warning::Timezone Football comparison unavailable. Check the fresh fixture guide.")
    path=Path("reports/broadcast_provider_trial.json")
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps({name:row["status"] for name,row in report.items()}))

if __name__=="__main__":
    main()
