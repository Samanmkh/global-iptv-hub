"""Promote explicitly reviewed exact VOD candidates from technical history.
Keep technical success separate from identity and publication approval.
"""
import json
from vod_scope import verified_fiction, film_preference, documentary, animation, excluded_vod, non_fiction_program, airdate_record, effective_year
import re
import hashlib
import math
from datetime import datetime, timezone, timedelta
from pathlib import Path
from urllib.parse import urlsplit, unquote
from playlist_guard import atomic_write
from build_vod import render
from episode_identity import compatible_file
from vod_year_policy import release_year

ROOT=Path(__file__).resolve().parents[1]
CLIP=re.compile(r"(?i)(?:^|[^a-z])(?:trailer|teaser|preview|sample|excerpt|clip)(?:[^a-z]|$)")

def license_hint(value):
    # A source claim is evidence for review, not proof of authorization.
    if not isinstance(value,str):
        return False
    p=urlsplit(value.strip())
    return p.scheme in ("https","http") and p.hostname=="creativecommons.org" and bool(re.fullmatch(r"/(?:licenses/by(?:-sa)?/(?:2\.0|2\.5|3\.0|4\.0)|publicdomain/(?:zero|mark)/1\.0)/?",p.path)) and not p.query and not p.fragment

def archive_publication_claim(candidate):
    """Read source claim only during final publication review; never grant rights."""
    from vod_metadata import fetch
    parsed=urlsplit(candidate["url"])
    if parsed.scheme!="https" or parsed.hostname!="archive.org" or parsed.port not in (None,443) or any((parsed.username,parsed.password,parsed.query,parsed.fragment)):
        return None
    parts=parsed.path.split("/",3)
    if len(parts)!=4 or parts[1]!="download" or not parts[2] or not parts[3]:
        return None
    ident,name=unquote(parts[2]),unquote(parts[3])
    if candidate.get("archive_id") not in (None,"ia:"+ident):
        return None
    payload=fetch(ident)
    if not any(f.get("name")==name and f.get("private") not in (True,"true","1") for f in payload.get("files",[])):
        return None
    return payload.get("metadata",{}).get("licenseurl")

def final_claim_ok(candidate, lookup):
    try:
        return license_hint(lookup(candidate))
    except (OSError,ValueError,KeyError,TypeError):
        return False

def classify(record):
    c=record.get("candidate",{})
    duration=record.get("duration")
    if not record.get("success"):
        return "technical_failure"
    if not isinstance(duration,(int,float)) or not math.isfinite(duration):
        return "unknown_duration"
    if CLIP.search(" ".join(str(c.get(k,"")) for k in ("title","archive_id","url"))):
        return "clip_or_trailer"
    if c.get("kind")=="series_review":
        return "series_identity_review"
    if duration<2400:
        return "short_or_episode_review"
    if duration>18000:
        return "long_or_collection_review"
    if record.get("codec")!="h264" or record.get("audio_codec")!="aac":
        return "codec_review"
    return "feature_length_candidate"

def select(history, approvals, now, claim_lookup=archive_publication_claim):
    selected=[]
    report={}
    seen=set()
    def quality(item):
        key,record=item
        def dimension(name):
            value=record.get(name)
            return value if isinstance(value,(int,float)) and math.isfinite(value) else 0
        return (-(release_year(approvals.get(key,{}).get("year"),now.year) or 0),-dimension("height"),-dimension("width"),key)
    for key,record in sorted(history.items(),key=quality):
        status=classify(record)
        approval=approvals.get(key,{})
        c=record.get("candidate",{})
        if excluded_vod(c,approval):
            report[key]="animation_excluded" if animation(c,approval) else "documentary_excluded"
            continue
        if non_fiction_program(c):
            report[key]="outside_feature_and_episode_scope"
            continue
        guide=airdate_record(c)
        if guide and not approval.get("approved"):
            report[key]="guide_year_"+guide["airdate"][:4]+"_unapproved"
            continue
        episode_mode=status=="series_identity_review"
        if (status=="feature_length_candidate" or episode_mode) and approval.get("approved") is True:
            url=c.get("url","")
            p=urlsplit(url)
            try:
                age=now-datetime.fromisoformat(record["checked_at"])
                fresh=timedelta(0)<=age<=timedelta(days=7)
            except (TypeError,ValueError,KeyError):
                fresh=False
            year=release_year(approval.get("year"),now.year)
            if year is None or not approval.get("year_reference"):
                status="release_year_review_required"
            elif not verified_fiction(approval):
                status="fiction_genre_review_required"
            elif record.get("end_ok") is not True:
                status="three_point_probe_required"
            elif not episode_mode and not film_preference(approval):
                status="film_country_or_imdb_review_required"
            elif guide and (not episode_mode or any(approval.get(k)!=guide[k] for k in ("season","episode"))):
                status="episode_mapping_mismatch"
            elif effective_year(c) is not None and release_year(effective_year(c),now.year)!=year:
                status="release_year_mismatch"
            elif not (fresh and p.scheme=="https" and p.hostname=="archive.org" and p.path.startswith("/download/") and not any((p.query,p.fragment,p.username,p.password)) and hashlib.sha256(url.encode()).hexdigest()==key and approval.get("url")==url and approval.get("title") and approval.get("rights_basis") and approval.get("identity_reference")):
                status="approval_or_freshness_mismatch"
            elif episode_mode and not compatible_file(c.get("title",""),p.path):
                status="episode_filename_mismatch"
            elif episode_mode and not (
                approval.get("kind")=="serie" and approval.get("series_id") and approval.get("series_title")
                and type(approval.get("season")) is int and type(approval.get("episode")) is int
                and 1<=approval["season"]<=99 and 1<=approval["episode"]<=999
                and 1200<=record["duration"]<=10800 and record.get("codec")=="h264" and record.get("audio_codec")=="aac"
                and (not c.get("episode_hint") or c["episode_hint"]=={"season":approval["season"],"episode":approval["episode"]})
            ):
                status="episode_mapping_mismatch"
            elif not episode_mode and approval.get("kind","movie")!="movie":
                status="approval_kind_mismatch"
            elif (("serie",approval["series_id"],approval["season"],approval["episode"]) if episode_mode else ("movie",approval.get("work_id"))) in seen or not approval.get("work_id"):
                status="duplicate_or_missing_identity"
            elif not final_claim_ok(c,claim_lookup):
                status="publication_license_evidence_required"
            else:
                identity=("serie",approval["series_id"],approval["season"],approval["episode"]) if episode_mode else ("movie",approval["work_id"])
                seen.add(identity)
                row=dict(id=key,kind="serie" if episode_mode else "movie",title=approval["title"],url=url,source=c["source"],rights_basis=approval["rights_basis"],year=year,year_reference=approval["year_reference"],group="Series" if episode_mode else "Movies",approved=True,duration=record["duration"])
                row.update({k:approval[k] for k in ("genre","genre_reference")})
                if episode_mode:
                    row.update({k:approval[k] for k in ("series_id","series_title","season","episode")})
                else:
                    row.update({k:approval[k] for k in ("imdb_id","imdb_rating","imdb_reference","production_countries","country_reference")})
                    row.update({k:approval[k] for k in ("original_languages","language_reference") if k in approval})
                selected.append(row)
                status="selected"
        report[key]=status
    return selected,report

def main():
    history=json.loads((ROOT/"data/vod_review_health.json").read_text())["history"]
    approvals=json.loads((ROOT/"config/vod_publication_approvals.json").read_text())["entries"]
    rows,report=select(history,approvals,datetime.now(timezone.utc))
    # Rebuild only the generated supplement; original pilot outputs are independently maintained.
    movie=render(rows,"movie").split("\n",1)[1]
    series=render(rows,"serie").split("\n",1)[1]
    for name,supplement in (("movies-test.m3u",movie),("series-test.m3u",series),("vod-test.m3u",movie+series)):
        path=ROOT/name
        original=path.read_text(encoding="utf-8")
        if not original.startswith("#EXTM3U\n"):
            raise ValueError("Invalid pilot output")
        atomic_write(path,original.rstrip("\n")+"\n"+supplement)
    summary=dict(selected=len(rows),movies=sum(r["kind"]=="movie" for r in rows),episodes=sum(r["kind"]=="serie" for r in rows),classifications=report)
    atomic_write(ROOT/"data/vod_promotion_report.json",json.dumps(summary,indent=2)+"\n")
    print(json.dumps({"vod_promotion":summary}))

if __name__=="__main__":
    main()
