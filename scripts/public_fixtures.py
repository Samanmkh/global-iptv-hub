"""Bounded, keyless supplemental fixture metadata. No broadcast or playback claims."""
import datetime as dt
import json
import time
import urllib.request
from zoneinfo import ZoneInfo

UTC = dt.timezone.utc
LOCAL = ZoneInfo("Europe/Istanbul")
ESPN = {"tur.1": "Super Lig", "ksa.1": "Saudi Pro League",
        "eng.fa": "FA Cup", "eng.league_cup": "Carabao Cup",
        "ita.coppa_italia": "Coppa Italia", "esp.copa_del_rey": "Copa del Rey",
        "uefa.europa": "UEFA Europa League", "uefa.europa.conf": "UEFA Conference League",
        "afc.champions": "AFC Champions League Elite", "usa.1": "MLS",
        "mex.1": "Liga MX", "arg.1": "Argentina Primera Division"}
SPORTSDB = {"4742": "Iran Persian Gulf Pro League", "4339": "Super Lig",
            "4668": "Saudi Pro League", "4506": "Coppa Italia"}
MAPPED = set(ESPN.values()) | set(SPORTSDB.values())


def fetch(url):
    req = urllib.request.Request(url, headers={"Accept": "application/json",
                                 "User-Agent": "Global-IPTV-Hub-fixtures/1.0"})
    with urllib.request.urlopen(req, timeout=6) as response:
        raw = response.read(4000001)
    if len(raw) > 4000000:
        raise ValueError("oversize")
    return json.loads(raw)


def fixture(provider, code, ident, kickoff, home, away, status):
    if (not str(ident).isdigit() or not status or not kickoff.tzinfo
            or not all(isinstance(x, str) and x.strip() for x in (home, away))
            or home.strip().casefold() == away.strip().casefold()):
        raise ValueError("invalid fixture")
    name = (ESPN if provider == "ESPN" else SPORTSDB)[code]
    return dict(id=f"{provider}:{ident}", competition=name, code=code,
                kickoff_utc=kickoff.astimezone(UTC).isoformat(),
                kickoff_istanbul=kickoff.astimezone(LOCAL).isoformat(),
                home=home.strip(), away=away.strip(), status=status, provider=provider,
                broadcast_verified=False, playback_verified=False)


def parse(code, row):
    if code in SPORTSDB:
        if str(row["idLeague"]) != code or row["strSport"] != "Soccer":
            return
        kickoff = dt.datetime.fromisoformat(row["dateEvent"] + "T" + row["strTime"])
        if not kickoff.tzinfo:
            kickoff = kickoff.replace(tzinfo=UTC)
        status = {"NS": "TIMED", "FT": "FINISHED", "AET": "FINISHED",
                  "PEN": "FINISHED", "1H": "IN_PLAY", "2H": "IN_PLAY",
                  "HT": "PAUSED"}.get(row.get("strStatus"))
        return fixture("TheSportsDB", code, row["idEvent"], kickoff,
                       row["strHomeTeam"], row["strAwayTeam"], status)
    match, = row["competitions"]
    if match.get("timeValid") is False:
        return
    info = match["status"]["type"]
    status = {"STATUS_SCHEDULED": "TIMED", "STATUS_FINAL": "FINISHED",
              "STATUS_FULL_TIME": "FINISHED", "STATUS_HALFTIME": "PAUSED",
              "STATUS_IN_PROGRESS": "IN_PLAY", "STATUS_FIRST_HALF": "IN_PLAY",
              "STATUS_SECOND_HALF": "IN_PLAY"}.get(info["name"])
    if info["name"] in ("STATUS_FINAL_AET", "STATUS_FINAL_PEN", "STATUS_FULL_PEN", "STATUS_FULL_AET") and info.get("completed") is True:
        status = "FINISHED"
    teams = {x["homeAway"]: x["team"]["displayName"] for x in match["competitors"]}
    game = fixture("ESPN", code, row["id"], dt.datetime.fromisoformat(row["date"]),
                   teams["home"], teams["away"], status)
    game["tv_listings"] = tv_listings(match)
    return game


def tv_listings(match):
    """Keep only explicit TV listings with a territory from the same competition."""
    rows = match.get("geoBroadcasts")
    result = set()
    for item in rows if isinstance(rows, list) else []:
        if not isinstance(item, dict):
            continue
        medium, channel = item.get("type"), item.get("media")
        if not isinstance(medium, dict) or medium.get("shortName") != "TV":
            continue
        label = channel.get("shortName") if isinstance(channel, dict) else None
        region = item.get("region")
        if (isinstance(label, str) and 0 < len(label.strip()) <= 90 and label.isprintable()
                and isinstance(region, str) and len(region) == 2 and region.isascii() and region.isalpha()):
            result.add((region.upper(), label.strip()))
    # Some scoreboards give names without a media type or country.
    # Preserve these as leads only and never infer a region from "national".
    known = {name.casefold() for _, name in result}
    plain = match.get("broadcasts")
    for item in plain if isinstance(plain, list) else []:
        names = item.get("names") if isinstance(item, dict) else None
        for name in names if isinstance(names, list) else []:
            if (isinstance(name, str) and 0 < len(name.strip()) <= 90 and name.isprintable()
                    and name.strip().casefold() not in known and "://" not in name):
                result.add(("Unspecified",name.strip()))
    return [{"territory": r, "channel": c} for r, c in sorted(result)]


def collect_public(now, primary, get=fetch, pause=time.sleep):
    result, checks, blocked = {}, [], set()
    start = time.monotonic()
    def read(code, url, source):
        if source in blocked or time.monotonic() - start > 90:
            checks.append(dict(source=source, code=code, status="skipped"))
            return
        pause(.35)
        check = dict(source=source, code=code, added=0, rejected=0)
        checks.append(check)
        try:
            data = get(url)
            if source == "ESPN" and [x["slug"] for x in data["leagues"]] != [code]:
                raise ValueError("unexpected league")
            rows = data["events"] or []
            if not isinstance(rows, list):
                raise ValueError("invalid rows")
            check.update(status="ok", received=len(rows))
            for row in rows:
                try:
                    item = parse(code, row)
                    if not item:
                        check["rejected"] += 1
                        continue
                    if item.get("tv_listings"):
                        check["events_with_listings"] = check.get("events_with_listings",0) + 1
                    delta = dt.datetime.fromisoformat(item["kickoff_utc"]) - now
                    if -dt.timedelta(days=1) <= delta <= dt.timedelta(days=3):
                        if item["id"] not in result:
                            check["added"] += 1
                        result[item["id"]] = item
                except (TypeError, ValueError, KeyError, AttributeError):
                    check["rejected"] += 1
        except (OSError, TypeError, ValueError, KeyError, AttributeError) as exc:
            check["status"] = str(getattr(exc, "code", type(exc).__name__))
            if check["status"] in ("401", "403", "429"):
                blocked.add(source)

    # Iran first. Use the next-game feed because season results can be truncated.
    def next_game(code):
        read(code, "https://www.thesportsdb.com/api/v1/json/123/eventsnextleague.php?id="+code,
             "TheSportsDB")
    if SPORTSDB["4742"] not in primary:
        next_game("4742")
    for code, name in ESPN.items():
        if name in primary:
            continue
        for offset in (0, 1):
            day = now.astimezone(UTC).date() + dt.timedelta(days=offset)
            read(code, f"https://site.api.espn.com/apis/site/v2/sports/soccer/{code}/scoreboard?dates={day:%Y%m%d}", "ESPN")
    covered = set(primary) | {m["competition"] for m in result.values()}
    for code, name in SPORTSDB.items():
        if code != "4742" and name not in covered:
            next_game(code)
    state = "ok" if checks and all(x["status"] == "ok" and not x["rejected"] for x in checks) else "partial_or_error"
    return list(result.values()), dict(status=state, checks=checks, added_matches=len(result),
        api_football="disabled", observed_competitions=sorted({m["competition"] for m in result.values()}))
