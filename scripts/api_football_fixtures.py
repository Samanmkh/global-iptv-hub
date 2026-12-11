"""Complementary fixture metadata only; no playback endpoints."""
import datetime as dt
import json
import urllib.request
import urllib.parse
from zoneinfo import ZoneInfo

TARGETS={128:"Argentina Primera Division",290:"Iran Persian Gulf Pro League",
203:"Super Lig",307:"Saudi Pro League",2:"UEFA Champions League",3:"UEFA Europa League",
848:"UEFA Conference League",45:"FA Cup",143:"Copa del Rey",137:"Coppa Italia",
9:"Copa America",17:"AFC Champions League Elite",253:"MLS",262:"Liga MX",
15:"FIFA Club World Cup",39:"Premier League",140:"La Liga",135:"Serie A",
78:"Bundesliga",61:"Ligue 1",94:"Primeira Liga",88:"Eredivisie",71:"Brasileirao",
13:"Copa Libertadores",1:"FIFA World Cup",4:"UEFA EURO"}
STATUS={"NS":"TIMED","1H":"IN_PLAY","2H":"IN_PLAY","HT":"PAUSED","ET":"EXTRA_TIME",
"P":"PENALTY_SHOOTOUT","FT":"FINISHED","AET":"FINISHED","PEN":"FINISHED",
"PST":"POSTPONED","CANC":"CANCELLED","ABD":"ABANDONED","SUSP":"SUSPENDED"}

def request(resource,key,params=None):
    url="https://v3.football.api-sports.io/"+resource
    if params:
        url+="?"+urllib.parse.urlencode(params)
    req=urllib.request.Request(url,headers={"x-apisports-key":key,"Accept":"application/json"})
    with urllib.request.urlopen(req,timeout=30) as response:
        raw=response.read(12_000_001)
    if len(raw)>12_000_000:
        raise ValueError("response size")
    data=json.loads(raw)
    if data.get("errors"):
        raise ValueError("provider returned errors")
    if int((data.get("paging") or {}).get("total",1))>1:
        raise ValueError("paginated response not complete")
    return data["response"]

def normalize(rows):
    result={}
    for row in rows:
        league=row.get("league") or {}
        competition=TARGETS.get(league.get("id"))
        fixture=row.get("fixture") or {}
        status=STATUS.get((fixture.get("status") or {}).get("short"))
        if not competition or not status or fixture.get("id") is None:
            continue
        try:
            kickoff=dt.datetime.fromisoformat(fixture["date"].replace("Z","+00:00"))
            if kickoff.tzinfo is None:
                continue
            kickoff=kickoff.astimezone(dt.timezone.utc)
        except (KeyError,ValueError,TypeError):
            continue
        teams=row.get("teams") or {}
        ident="af:"+str(fixture["id"])
        result[ident]=dict(id=ident,competition=competition,code=str(league["id"]),
            kickoff_utc=kickoff.isoformat(),kickoff_istanbul=kickoff.astimezone(ZoneInfo("Europe/Istanbul")).isoformat(),
            home=(teams.get("home") or {}).get("name"),away=(teams.get("away") or {}).get("name"),
            status=status,provider="api-football",broadcast_verified=False,playback_verified=False)
    return sorted(result.values(),key=lambda r:(r["kickoff_utc"],r["id"]))

def collect(key,now):
    # Account status before spending quota; keep 20 requests in reserve.
    status=request("status",key)
    requests=status.get("requests") or {}
    remaining=int(requests.get("limit_day",0))-int(requests.get("current",0))
    if remaining<23:
        return [],dict(status="quota_reserve",remaining=remaining)
    rows=[]
    errors=[]
    for offset in (0,1):
        day=(now.astimezone(ZoneInfo("Europe/Istanbul")).date()+dt.timedelta(days=offset)).isoformat()
        try:
            rows.extend(request("fixtures",key,{"date":day,"timezone":"Europe/Istanbul"}))
        except Exception as exc:
            errors.append(type(exc).__name__)
            break
    matches=normalize(rows)
    return matches,dict(status="partial_or_error" if errors else "ok",errors=errors,
        remaining_before=remaining,observed_competitions=sorted({r["competition"] for r in matches}),
        note="Observed fixtures only; absent competitions may be idle or restricted. Mapping IDs provisional until verified against league catalogue.")
