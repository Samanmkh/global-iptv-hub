"""Join dated TV listings to fixture metadata and exact playlist labels."""
from datetime import timedelta
from html import escape
import json
import re
from zoneinfo import ZoneInfo

from monitor_football import timestamp

ALIASES = {
    "Carabao Cup": {"AFC Bournemouth":"Bournemouth", "Bradford":"Bradford City", "Man City":"Manchester City"},
    "Copa del Rey": {"Zamora CF":"Zamora", "Antequera CF":"Antequera", "Deportivo La Coruña":"Deportivo", "Deportivo Alavés":"Alavés"},
    "Saudi Pro League": {"Al Hazm":"Al Hazem", "Neom SC":"NEOM"},
    "Serie A": {"Atalanta BC":"Atalanta", "Genoa CFC":"Genoa", "Juventus FC":"Juventus", "AC Monza":"Monza"},
    "La Liga": {"RCD Espanyol de Barcelona":"Espanyol", "RC Celta de Vigo":"Celta Vigo"},
    "Premier League":{"Hull City AFC":"Hull City","Tottenham Hotspur FC":"Tottenham"},
    "Primeira Liga":{"Sport Lisboa e Benfica":"Benfica","SL Benfica":"Benfica","SC Braga":"Braga","Sporting Clube de Braga":"Braga"}
}
FEEDS = {
    ("DE","SPORT1"): ("Football", {"Sport1 (Germany)"}),
    ("DE","Sport1"): ("Football", {"Sport1 (Germany)"}),
    ("TR","TRT 1"): ("Football", {"TRT 1"}),
    ("BH","Bahrain Sports 1"): ("Football", {"Bahrain Sports 1"}),
    ("BH","Bahrain Sports 2"): ("Football", {"Bahrain Sports 2"}),
    ("OM","Oman Sports TV"): ("Football", {"Oman Sports TV"}),
    ("TR","HT Spor"): ("Football", {"HT Spor"}),
    ("TR","Tivibu Spor"): ("Football", {"Tivibu Spor"}),
    ("IQ","Al Iraqia Sport"): ("Football", {"Al Iraqia Sport"}),
    ("KW","KTV Sport"): ("Football", {"KTV Sport"}),
    ("US","Fubo Sports Network"): ("Football", {"Fubo Sports Network"}),
    ("TR","TRT Spor"): ("Football", {"TRT Spor", "TRT Spor (fixed variant)"}),
    ("TR","A Spor"): ("Football", {"A Spor"}),
    ("IR","IRIB Varzesh"): ("Iran - IRIB", {"Varzesh TV"}),
    ("IR","IRIB TV3"): ("Iran - IRIB", {"IRIB 3"}),
    ("IR","Sahand TV"): ("Iran - IRIB", {"Sahand TV"}),
    ("IR","Tabarestan TV"): ("Iran - IRIB", {"Tabarestan TV"}),
}


def same_game(m, row):
    comp = {"EFL Cup":"Carabao Cup", "efl-cup":"Carabao Cup"}.get(row.get("competition"),row.get("competition"))
    if comp != m["competition"] or timestamp(row.get("kickoff_utc")) != timestamp(m["kickoff_utc"]):
        return False
    aliases = ALIASES.get(comp, {})
    def team(x):
        return aliases.get(x, x).strip().casefold() if isinstance(x,str) else ""
    return all(team(m[k]) and team(m[k]) == team(row.get(k)) for k in ("home","away"))


def playlist(text):
    items = []
    for line in text.splitlines():
        if not line.startswith("#EXTINF") or 'tvg-type="live"' not in line:
            continue
        group = re.search(r'group-title="([^"]+)"', line)
        name = re.search(r',([^,]+) \[([a-f0-9]{8})\]$', line)
        if group and name:
            items.append((group[1], name[1], name[2], 'x-iptv-recheck="true"' in line))
    return items


def resolve(region, name, items):
    group, labels = FEEDS.get((region, name), (None, set()))
    return [f"{g} / {label} [{suffix}]" + (" (recheck)" if flag else "")
            for g,label,suffix,flag in items if g == group and label in labels]


def cell(x):
    return escape(" ".join(str(x).split())).replace("|", "&#124;").replace("@","&#64;")


def build(fixtures, curated, findings, extra, items, now):
    checked = timestamp(fixtures.get("checked_at"))
    if not checked or not timedelta(0) <= now-checked <= timedelta(hours=2):
        return None
    games = []
    for m in sorted(fixtures["matches"], key=lambda v:v["kickoff_utc"]):
        kickoff = timestamp(m.get("kickoff_utc"))
        if not kickoff or not m.get("home") or not m.get("away"):
            continue
        state = m.get("status")
        listings = set()
        def add(region, channel, kind, url):
            if region and isinstance(channel,str) and channel.strip() and isinstance(url,str) and re.fullmatch(r'https://[^\s<>()|]+',url):
                listings.add((str(region),channel.strip(),kind,url))
        for row in curated:
            if row.get("coverage_type") == "scheduled_live_match" and same_game(m,row):
                kind = "reviewed" if row.get("schedule_verified") is True else "lead"
                add(row.get("territory"), row.get("broadcaster"), kind, row.get("evidence_url"))
        for row in findings:
            if (row.get("fixture_id") == m["id"] and row.get("status") == "documented_lead") or same_game(m,row):
                for region, label in (row.get("country_listings") or {}).items():
                    add(region,label,"provider",row.get("evidence_url"))
        candidates = [extra.get(m["id"],{})]
        candidates.extend(v for k,v in extra.items() if str(k).startswith("exact:"))
        for specific in candidates:
            if not same_game(m,specific):
                continue
            for row in specific.get("listings",[]):
                for channel in row["broadcasters"]:
                    add(row["territory"],channel,row["kind"],row["evidence_url"])
        if state in {"CANCELLED","SUSPENDED","ABANDONED","POSTPONED"}:
            listings.clear()
        links, feeds = [], set()
        for region,label,kind,url in sorted(listings,key=lambda x:(x[0]!="TR",x[0]!="IR",x)):
            links.append(f"[{cell(region)} · {cell(label)} ({cell(kind)})]({url})")
            feeds.update(resolve(region,label,items))
        if any(region=="TR" and label=="HT Spor" for region,label,_,_ in listings):
            links.append("[HT Spor · official player](https://www.htspor.com/canli-yayin)")
        games.append((kickoff, m, links, sorted(feeds)))
    if not games:
        return None
    tz = ZoneInfo("Europe/Istanbul")
    summary = dict(fixtures=len(games), with_listings=sum(bool(g[2]) for g in games),
                   with_playlist_labels=sum(bool(g[3]) for g in games))
    lines = ["# Football on TV", "", "Fixture snapshot "+checked.astimezone(tz).strftime("%Y-%m-%d %H:%M Istanbul"),
             "", "Click a listing for evidence. Times follow the fixture feed. Leads and provider listings are provisional. Folder labels identify candidates only. Access, commentary and actual match playback are unverified. A dash means no reviewed mapping.", ""]
    for title, finished in [("Upcoming and ongoing",False),("Finished",True)]:
        lines.extend(["## "+title,"","| Istanbul | Competition | Fixture | Territory and broadcaster | Playlist candidates |","|---|---|---|---|---|"])
        for kickoff,m,links,feeds in games:
            if (m.get("status")=="FINISHED") != finished:
                continue
            lines.append("| "+" | ".join([kickoff.astimezone(tz).strftime("%d %b %H:%M"),cell(m["competition"]),
                    cell(m["home"])+" – "+cell(m["away"]),"<br>".join(links) or "—",
                    "<br>".join(map(cell,feeds)) or "—"])+" |")
        lines.append("")
    return summary, "\n".join(lines)


def write_guide(root, output, fixtures, curated, report, now):
    extra = json.loads((root/"config/fixture_listings.json").read_text())
    items = playlist((root/"global-test.m3u").read_text())
    result = build(fixtures, curated, report["findings"], extra, items, now)
    if result:
        report["guide_summary"], guide = result
        status = report.get("fallback_status","unknown")
        espn = sum(n for k,n in report.get("by_source",{}).items() if k.startswith("espn_"))
        note = f"Timezone Football status: {status}. Fresh ESPN broadcast leads: {espn}. Unspecified means no territory was supplied."
        guide = guide.replace("## Upcoming and ongoing", note+"\n\n## Upcoming and ongoing",1)
        (output/"football-guide.md").write_text(guide, encoding="utf-8")
        print("Fixture guide:", report["guide_summary"])
