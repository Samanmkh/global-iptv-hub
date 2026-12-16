"""Schedule leads only. No streaming, playback or access claims."""
import json
import re
import urllib.request
from collections import Counter
from datetime import datetime, timedelta
from urllib.parse import urljoin, urlsplit

from broadcast_provider_trial import MAX_BYTES, PROVIDERS


def timestamp(value):
    try:
        value = datetime.fromisoformat(value)
        return value if value.tzinfo else None
    except (ValueError, TypeError):
        return None


def in_window(value, now):
    dt = timestamp(value)
    return bool(dt and abs(dt - now) <= timedelta(hours=24))


def provider_leads(payload, now):
    generated = timestamp(payload.get("generated"))
    if not generated or not timedelta(0) <= now - generated <= timedelta(hours=24):
        return [], "stale"
    matches = payload["matches"]
    if not isinstance(matches, list):
        raise ValueError("Invalid schedule")
    rows = {}
    for m in matches:
        if not isinstance(m, dict) or not in_window(m.get("kickoff"), now):
            continue
        if str(m.get("status")).upper() in {"POSTPONED", "SUSPENDED", "ABANDONED", "CANCELLED", "CANCELED"}:
            continue
        if not all(isinstance(m.get(k), str) and m[k].strip() for k in ("home","away","url")):
            continue
        try:
            url = urlsplit(urljoin("https://timezone.football/", m["url"]))
        except ValueError:
            continue
        if url.scheme != "https" or url.netloc != "timezone.football" or "/match/" not in url.path:
            continue
        tv = m.get("tv")
        if not isinstance(tv, dict):
            continue
        listings = {k.upper(): v.strip()[:240] for k, v in tv.items()
                    if isinstance(k, str) and re.fullmatch("[a-zA-Z]{2}", k)
                    and isinstance(v, str) and v.strip() and "://" not in v}
        if not listings:
            continue
        link = "https://timezone.football" + url.path
        key = "provider-only:" + link + "|" + m["kickoff"]
        rows[key] = dict(key=key, home=m["home"], away=m["away"],
                         competition=m.get("competition"), kickoff_utc=timestamp(m["kickoff"]).astimezone(now.tzinfo).isoformat(),
                         evidence_url=link, country_listings=listings,
                         status="provider_only", schedule_verified=False,
                         playback_verified=False, access_verified=False)
    return list(rows.values()), "leads" if rows else "no_eligible_listings"


def fetch_provider():
    req = urllib.request.Request(PROVIDERS["Timezone Football"],
        headers={"Cache-Control":"no-cache", "Accept": "application/json", "User-Agent": "Global-IPTV-Hub-schedule-metadata/1.0"})
    with urllib.request.urlopen(req, timeout=20) as response:
        raw = response.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("Schedule too large")
    payload = json.loads(raw)
    if not isinstance(payload, dict):
        raise ValueError("Expected schedule object")
    return payload


def supplement(report, now, fixture, curated, payload=None):
    matches = fixture.get("matches") or []
    report["fixture_cache"] = dict(checked_at=fixture.get("checked_at"), total=len(matches),
        within_24h=sum(in_window(m.get("kickoff_utc"), now) for m in matches),
        supplemental_status=(fixture.get("supplemental") or {}).get("status"))
    report["guide_status"] = report["status"]
    report["matched_count"] = len(report["findings"])
    if payload is not None or not report["findings"]:
        try:
            payload = fetch_provider() if payload is None else payload
            rows, status = provider_leads(payload, now)
            report["fallback_generated"] = payload.get("generated")
            report["fallback_status"] = status
            seen = {x.get("evidence_url") for x in report["findings"]}
            report["findings"].extend(row for row in rows if row["evidence_url"] not in seen)
        except (ValueError, KeyError, TypeError, AttributeError, OSError) as exc:
            report["fallback_status"] = type(exc).__name__
    report["findings"].extend(espn_leads(fixture, now))
    # Reuse previously reviewed listings only within the requested match window.
    for row in curated:
        if (row.get("schedule_verified") is True and row.get("coverage_type") == "scheduled_live_match"
                and in_window(row.get("kickoff_utc"), now) and row.get("key")
                and str(row.get("evidence_url", "")).startswith("https://")):
            item = {k: row.get(k) for k in ("home", "away", "competition", "kickoff_utc",
                    "broadcaster", "territory", "evidence_url")}
            item.update(key="curated:" + row["key"], status="curated_schedule",
                        schedule_verified=True, playback_verified=False)
            report["findings"].append(item)
    report["findings"] = list({r["key"]: r for r in report["findings"]}.values())
    report["by_source"] = dict(Counter(r["status"] for r in report["findings"]))
    report["status"] = "has_listings" if report["findings"] else "no_listings"
    return report


def espn_leads(fixture, now):
    leads = []
    matches = fixture.get("matches") or []
    # Keep fixture-specific TV metadata independent of the curated file and provider age.
    checked = timestamp(fixture.get("checked_at"))
    if checked and timedelta(0) <= now - checked <= timedelta(hours=2):
        for game in matches:
            ident = game.get("id")
            if (game.get("provider") != "ESPN" or not re.fullmatch(r"ESPN:[0-9]+", str(ident))
                    or game.get("status") not in {"TIMED", "IN_PLAY", "PAUSED", "FINISHED"}
                    or not in_window(game.get("kickoff_utc"), now)):
                continue
            for entry in game.get("tv_listings") or []:
                region, label = entry["territory"], entry["channel"]
                leads.append(dict(
                    key=f"espn-tv:{ident}:{region}:{label}", fixture_id=ident,
                    home=game["home"], away=game["away"], competition=game["competition"],
                    kickoff_utc=game["kickoff_utc"], country_listings={region: label},
                    evidence_url="https://www.espn.com/soccer/match/_/gameId/" + ident.split(":")[1],
                    status="espn_broadcast_lead" if region == "Unspecified" else "espn_tv_lead", playback_verified=False, schedule_verified=False))
    return leads
