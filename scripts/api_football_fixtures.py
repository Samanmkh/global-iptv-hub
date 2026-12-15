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

class ProviderResponseError(ValueError):
    def __init__(self, reason, details=None):
        super().__init__(reason)
        self.reason=reason
        self.details=details or {}

def request(resource,key,params=None):
    url="https://v3.football.api-sports.io/"+resource
    if params:
        url+="?"+urllib.parse.urlencode(params)
    req=urllib.request.Request(url,headers={"x-apisports-key":key,"Accept":"application/json"})
    with urllib.request.urlopen(req,timeout=30) as response:
        raw=response.read(12_000_001)
    if len(raw)>12_000_000:
        raise ProviderResponseError("response_size_limit")
    try:
        data=json.loads(raw)
    except ValueError:
        raise ProviderResponseError("invalid_json") from None
    if not isinstance(data,dict):
        raise ProviderResponseError("invalid_envelope")
    if data.get("errors"):
        # Only fixed categories, never log arbitrary provider text or secrets.
        known={"plan","requests","rateLimit","token","date","timezone","season","league","access","page"}
        errors=data["errors"]
        categories=sorted(set(errors)&known) if isinstance(errors,dict) else []
        details={"categories": categories}
        if "access" in categories:
            # Only fixed labels reach logs, even if the remote error echoes a key.
            message=str(errors["access"]).casefold()
            details["resource"]="status" if resource=="status" else "fixtures"
            details["hint"]=next((label for label, words in (
                ("origin_restriction", ("ip address", "allowed ip", "domain", "whitelist")),
                ("inactive_account", ("suspended", "disabled", "inactive", "blocked")),
                ("subscription", ("subscription", "plan", "expired")),
                ("credentials", ("api key", "api-key", "apikey", "token", "key is")),
                ("quota", ("quota", "limit", "requests")),
            ) if any(word in message for word in words)), "unspecified")
        raise ProviderResponseError("provider_error", details)
    try:
        pages=int((data.get("paging") or {}).get("total",1))
    except (TypeError,ValueError):
        raise ProviderResponseError("invalid_paging") from None
    if pages>1:
        raise ProviderResponseError("paginated_response",{"pages":pages})
    payload=data.get("response")
    if not isinstance(payload,dict if resource=="status" else list):
        raise ProviderResponseError("invalid_payload")
    return payload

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

def collect(key,now,include_tomorrow=True):
    # Account status before spending quota; keep 20 requests in reserve.
    status=request("status",key)
    requests=status.get("requests") or {}
    remaining=int(requests.get("limit_day",0))-int(requests.get("current",0))
    offsets=(0,1) if include_tomorrow else (0,)
    if remaining<21+len(offsets):
        return [],dict(status="quota_reserve",remaining=remaining)
    rows=[]
    errors=[]
    day_results=[]
    for offset in offsets:
        day=(now.astimezone(ZoneInfo("Europe/Istanbul")).date()+dt.timedelta(days=offset)).isoformat()
        try:
            daily=request("fixtures",key,{"date":day,"timezone":"Europe/Istanbul"})
            rows.extend(daily)
            day_results.append(dict(date=day,status="ok",rows=len(daily)))
        except Exception as exc:
            reason=exc.reason if isinstance(exc,ProviderResponseError) else type(exc).__name__
            errors.append(reason)
            day_results.append(dict(date=day,status="error",reason=reason,
                details=exc.details if isinstance(exc,ProviderResponseError) else {}))
            # No retry or pagination requests. A failed day must not erase a good day.
            if isinstance(exc,ProviderResponseError) and reason=="provider_error" and set(exc.details.get("categories",[]))&{"requests","rateLimit","token","access"}:
                break
    matches=normalize(rows)
    return matches,dict(status="partial_or_error" if errors else "ok",errors=errors,
        remaining_before=remaining,day_results=day_results,requested_day_offsets=list(offsets),observed_competitions=sorted({r["competition"] for r in matches}),
        note="Observed fixtures only; absent competitions may be idle or restricted. Mapping IDs provisional until verified against league catalogue.")
