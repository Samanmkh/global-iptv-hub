"""Build a bounded technical review queue from archival metadata, not a public playlist."""
import json
from vod_scope import documentary, animation, excluded_vod, non_fiction_program, airdate_record, effective_year
import re
import hashlib
from pathlib import Path
from urllib.parse import quote, urlsplit
from datetime import datetime, timezone, timedelta
from playlist_guard import atomic_write
from episode_identity import episode_hint, compatible_file
from vod_year_policy import release_year
from vod_film_metadata import normalized
from vod_scope import film_preference, verified_fiction

ROOT=Path(__file__).resolve().parents[1]
LIMIT=10
RECHECK_LIMIT=5

def license_hint(value):
    # A source claim is evidence for review, not proof of authorization.
    if not isinstance(value,str):
        return False
    p=urlsplit(value.strip())
    return p.scheme in ("https","http") and p.hostname=="creativecommons.org" and bool(re.fullmatch(r"/(?:licenses/by(?:-sa)?/(?:2\.0|2\.5|3\.0|4\.0)|publicdomain/(?:zero|mark)/1\.0)/?",p.path)) and not p.query and not p.fragment

SERIES_EXCLUDE=re.compile(r"(?i)\b(?:commercials?|promos?|trailers?|teasers?|clips?|excerpts?|roller[ -]derby|advertisements?)\b")
EPISODE_HINT=re.compile(r"(?i)(?:\bS\d{1,2}[ ._-]*E\d{1,3}\b|\bseason\s*\d{1,2}\b|\bepisode\s*\d{1,3}\b|\b\d{1,2}x\d{1,3}\b)")

TITLE_YEAR = re.compile(r"[(\[]\s*((?:18|19|20)\d{2})(?=\s*[,;)\]])")


def compilation_hint(title, key):
    """Flag multi-film listings, including date-suffixed paired upload IDs."""
    name = re.sub(r"[_-]+", " ", str(key or "").casefold())
    label = str(title or "").casefold()
    return bool(re.search(r"\bshort\s*film\b",label) or re.search(r"\b(?:top\s*\d+\s+(?:full\s+)?movies|double feature|movie compilation|full movies)\b", label)
                or re.search(r"\band\b.+\bfull movie(?: \d+)*$", name))


def title_year_conflict(title, year):
    """Defer explicit conflicting dates without inferring a release year."""
    return any(int(value) != year for value in TITLE_YEAR.findall(title))


def series_rank(row):
    text=row.get("title","")+" "+row.get("archive_id","")
    return 0 if EPISODE_HINT.search(text) else 1

def duration_hint(value):
    """Use archive seconds only for scheduling. Playback checks measure duration."""
    try:
        seconds=float(value)
    except (ValueError,TypeError,OverflowError):
        return None
    return seconds if 0 < seconds <= 86400 else None


def choose(candidates,items,history,now,limit=LIMIT,film_metadata=None,identity_gate=False,approvals=None,series_metadata=None):
    verified={}
    for row in (film_metadata or {}).values():
        if row.get("status")=="matched" and film_preference(row) and (not identity_gate or verified_fiction(row)):
            try:
                fresh=timedelta(0)<=now-datetime.fromisoformat(row["checked_at"])<=timedelta(days=14)
            except (KeyError,ValueError,TypeError):
                fresh=False
            if fresh:
                verified[(normalized(row.get("title")),row.get("year"))]=row["imdb_id"]
    out=[]
    for key,item in items.items():
        if not re.fullmatch(r"ia:[A-Za-z0-9_.-]{1,160}",key) or item.get("status")!="metadata_ok":
            continue
        candidate=candidates.get(key,{})
        if non_fiction_program(item) or non_fiction_program(candidate) or excluded_vod(candidate,item,{"archive_id":key}):
            continue
        year=release_year(item.get("year"),now.year)
        if year is None or (candidate.get("year") is not None and release_year(candidate.get("year"),now.year)!=year):
            continue
        is_series=bool({"continuing_series_candidate","series_candidate","open_series_candidate","long_series_candidate","web_series_candidate"} & set(candidate.get("discovered_categories",[]) + [candidate.get("kind")]))
        title=item.get("title") or candidate.get("title")
        if not isinstance(title,str) or not title.strip():
            continue
        if title_year_conflict(title, year) or compilation_hint(title, key):
            continue
        if SERIES_EXCLUDE.search((title+" "+key).replace("_"," ")):
            continue
        files=[]
        multiple=sum(str(f.get("name","")).lower().endswith(".mp4") for f in item.get("files",[]))>1
        for f in item.get("files",[]):
            if excluded_vod(f):
                continue
            name=f.get("name")
            if not isinstance(name,str) or not name.lower().endswith(".mp4") or any(x in name for x in ("\\","\r","\n")) or any(x in ("",".","..") for x in name.split("/")):
                continue
            try:
                size=int(f.get("size") or 0)
                height=int(f.get("height") or 0)
            except (ValueError,TypeError):
                continue
            if size<1000000 or size>4000000000:
                continue
            if is_series and not compatible_file(title,name,multiple=multiple):
                continue
            if SERIES_EXCLUDE.search(name.replace("_"," ")):
                continue
            seconds=duration_hint(f.get("length"))
            low,high=(1200,10800) if is_series else (2400,18000)
            if seconds is not None and not low<=seconds<=high:
                continue
            feature=not is_series and seconds is not None and 2400<=seconds<=18000
            files.append((seconds is not None,feature,height,size,name,seconds or 0))
        if not files:
            continue
        _,feature,_,_,name,seconds=max(files)
        url="https://archive.org/download/"+quote(key[3:],safe="")+"/"+quote(name,safe="/")
        ident=hashlib.sha256(url.encode()).hexdigest()
        guide=airdate_record(dict(id=ident,archive_id=key,title=title[:300]))
        if guide:
            year=release_year(guide["airdate"][:4],now.year)
            if year is None:
                continue
            is_series=True
            feature=False
        if identity_gate:
            if is_series:
                approval=(approvals or {}).get(ident,{})
                # Identity evidence can come from independent metadata without publication approval.
                from vod_series_metadata import target
                evidence=(series_metadata or {}).get(key,{})
                query=target(candidate,item,now)
                try:
                    fresh=timedelta(0)<=now-datetime.fromisoformat(evidence["checked_at"])<=timedelta(days=14)
                except (KeyError,ValueError,TypeError):
                    fresh=False
                independent=bool(query and fresh and evidence.get("status")=="matched"
                    and evidence.get("query")==query and verified_fiction(evidence)
                    and evidence.get("identity_reference") and evidence.get("year")==year
                    and episode_hint(name)=={"season":query["season"],"episode":query["episode"]}
                    and compatible_file(title,name,multiple=True))
                reviewed=bool(approval.get("url")==url and approval.get("kind")=="serie" and approval.get("identity_reference") and approval.get("year_reference") and release_year(approval.get("year"),now.year)==year and verified_fiction(approval))
                if not (independent or reviewed):
                    continue
            elif (normalized(title),year) not in verified:
                continue
        old=history.get(ident,{})
        if old:
            try:
                age=now-datetime.fromisoformat(old["checked_at"])
                if age<timedelta(days=7 if old.get("success") else 2):
                    continue
            except (KeyError,ValueError,TypeError):
                pass
        out.append(dict(id=ident,archive_id=key,title=title[:300],kind="series_review" if is_series else "movie",url=url,
                        year=year,feature_hint=feature,duration_hint=seconds or None,
                        source=candidate.get("source"),license_claim=item.get("license_claim"),approved=False,
                        episode_hint=({k:guide[k] for k in ("season","episode")} if guide else episode_hint(title,key,name) if is_series else None)))
    out.sort(key=lambda r:(-r["year"],r["id"] in history,history.get(r["id"],{}).get("checked_at",""),r["id"]))
    cap=max(0,min(limit,LIMIT))
    # Reserve up to half per format, descending within each. Fill unused seats.
    ranked=sorted(out,key=lambda r:(-r["year"],r["duration_hint"] is None,
                                      0 if r.get("episode_hint") else 1+series_rank(r)))
    # Favor entries from ongoing series within the same year, never auto-approve.
    def continuing(row):
        source=candidates.get(row["archive_id"],{})
        return ("continuing_series_candidate" in source.get("discovered_categories",[])
                or source.get("kind")=="continuing_series_candidate")
    movies=[r for r in ranked if r["kind"]=="movie"]
    for row in movies:
        match=verified.get((normalized(row["title"]),row["year"]))
        if match:
            row["metadata_match_hint"]=match
    movies.sort(key=lambda r:(not bool(r.get("metadata_match_hint")),-r["year"]))
    series=sorted((r for r in ranked if r["kind"]=="series_review"),key=lambda r:(-r["year"],not continuing(r)))
    chosen=movies[:cap//2]+series[:cap//2]
    if len(movies)<cap//2:
        chosen=movies+series[:cap-len(movies)]
    used={r["id"] for r in chosen}
    chosen.extend([r for r in ranked if r["id"] not in used][:cap-len(chosen)])
    return sorted(chosen,key=lambda r:-r["year"])

def reviewed_due(history, approvals, now, limit=RECHECK_LIMIT):
    """Renew exact identity-reviewed candidates independently of their publication flag."""
    eligible=[]
    for key, approval in approvals.items():
        record=history.get(key,{})
        row=record.get("candidate",{})
        if excluded_vod(row,approval) or (airdate_record(row) and effective_year(row)!=release_year(approval.get("year"),now.year)):
            continue
        if not verified_fiction(approval):
            continue
        if release_year(approval.get("year"),now.year) is None or approval.get("diagnostic_test_authorized") is False or not row.get("url") or approval.get("url")!=row["url"] or hashlib.sha256(row["url"].encode()).hexdigest()!=key:
            continue
        try:
            parsed=urlsplit(row["url"])
        except (ValueError,TypeError):
            continue
        if parsed.scheme!="https" or parsed.hostname!="archive.org" or not parsed.path.startswith("/download/") or any((parsed.username,parsed.password,parsed.query,parsed.fragment)):
            continue
        try:
            age=now-datetime.fromisoformat(record["checked_at"])
        except (KeyError,ValueError,TypeError):
            continue
        eligible.append((age,key,row,record.get("success")))
    # Four refreshes per day, reserve one day of headroom before seven-day expiry.
    # Keep the same request budget even if a large batch was published together.
    capacity=max(1,4*limit)
    days=max(2,min(5,6-(len(eligible)+capacity-1)//capacity))
    due=[(-age,key,row) for age,key,row,passed in eligible
         if age>=timedelta(days=days if passed else 1)]
    return [r for _,_,r in sorted(due)[:max(0,limit)]]

approved_due=reviewed_due  # Compatibility for existing callers.

def main():
    from probe_vod import probe
    import time
    candidates=json.loads((ROOT/"data/vod_discovery.json").read_text())["candidates"]
    items=json.loads((ROOT/"data/vod_metadata.json").read_text())["items"]
    path=ROOT/"data/vod_review_health.json"
    state=json.loads(path.read_text()) if path.exists() else {"history":{}}
    history=state["history"]
    now=datetime.now(timezone.utc)
    approvals=json.loads((ROOT/"config/vod_publication_approvals.json").read_text())["entries"]
    film_path=ROOT/"data/vod_film_metadata.json"
    film_metadata=json.loads(film_path.read_text()).get("items",{}) if film_path.exists() else {}
    series_path=ROOT/"data/vod_series_metadata.json"
    series_metadata=json.loads(series_path.read_text()).get("items",{}) if series_path.exists() else {}
    renew=reviewed_due(history,approvals,now)
    renewal_ids={r["id"] for r in renew}
    queue=renew+[r for r in choose(candidates,items,history,now,limit=LIMIT-len(renew),film_metadata=film_metadata,identity_gate=True,approvals=approvals,series_metadata=series_metadata) if r["id"] not in renewal_ids]
    queue.sort(key=lambda r:-int(effective_year(r) or approvals.get(r["id"],{}).get("year") or 0))
    passed=0
    for row in queue:
        result=probe(row)
        passed+=bool(result.get("success"))
        history[row["id"]]=dict(candidate=row,checked_at=datetime.now(timezone.utc).isoformat(),**result)
        time.sleep(3)
    state["last_report"]=dict(tested=len(queue),passed=passed,total=len(history),identity_rechecks=len(renew),approved_rechecks=sum(approvals.get(r["id"],{}).get("approved") is True for r in renew),series_review=sum(r.get("kind")=="series_review" for r in queue),published=0)
    state["last_report"]["feature_hints"]=sum(bool(r.get("feature_hint")) for r in queue)
    state["last_report"]["feature_passes"]=sum(
        r["kind"]=="movie" and bool(history[r["id"]].get("success"))
        and 2400<=(duration_hint(history[r["id"]].get("duration")) or 0)<=18000 for r in queue)
    state["last_report"]["episode_passes"]=sum(
        r["kind"]=="series_review" and bool(history[r["id"]].get("success"))
        and 1200<=(duration_hint(history[r["id"]].get("duration")) or 0)<=10800 for r in queue)
    state["last_report"]["movie_review"]=sum(r["kind"]=="movie" for r in queue)
    state["last_report"]["metadata_matched_movies"]=sum(bool(r.get("metadata_match_hint")) for r in queue)
    state["last_report"]["review_years"]=[effective_year(r) for r in queue]
    atomic_write(path,json.dumps(state,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps({"vod_review":state["last_report"]}))

if __name__=="__main__":
    main()
