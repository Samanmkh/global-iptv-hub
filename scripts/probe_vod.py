"""Playback and seek checks for independently test-authorized VOD pilots."""
import json
import math
from vod_scope import documentary, animation, excluded_vod
import re
import time
import subprocess
from pathlib import Path
from urllib.parse import urlsplit
from playlist_guard import atomic_write
from build_vod import render

ROOT=Path(__file__).resolve().parents[1]
HOSTS={"download.blender.org","commons.wikimedia.org","storage.googleapis.com","raw.githubusercontent.com","archive.org"}

def diagnostics(r):
    err=r.stderr.lower()
    # Keep only fixed diagnostic labels; never emit remote URLs or response text.
    signatures = {"http_403": r"\b403\b|forbidden", "http_404": r"\b404\b|not found", "http_429": r"\b429\b", "http_5xx": r"http[^\n]*\b5\d\d\b", "tls": r"certificate|tls|ssl", "dns": r"resolve hostname|name resolution|name or service not known", "encoder": r"encoder|frame threading", "muxer": r"muxer|writing header|output file", "range": r"range|partial file|stream ends prematurely", "permission": r"permission denied", "eof": r"end of file", "option": r"option not found|unrecognized option", "resource": r"resource temporarily unavailable|cannot allocate memory"}
    codes=[k for k,v in signatures.items() if re.search(v,err)]
    terms={"network":("http error","connection","timed out","i/o error"),"audio_missing":("matches no streams",),"decode":("error while decoding","invalid data"),"seek":("could not seek","seek failed"),"protocol":("whitelist","protocol not found")}
    return dict(exit_code=r.returncode,error_lines=len(r.stderr.splitlines()),signatures=codes,classes=[k for k,v in terms.items() if any(t in err for t in v)] or (["other"] if err.strip() else []))
def probe(row):
    url=row["url"]
    p=urlsplit(url)
    if p.scheme!="https" or p.hostname not in HOSTS or p.username or p.password or p.query or p.fragment:
        return {"success":False,"reason":"outside_pilot_hosts"}
    common=["-v","error","-protocol_whitelist","http,https,tcp,tls,crypto","-rw_timeout","10000000"]
    try:
        result=subprocess.run(["ffprobe",*common,"-show_streams","-show_format","-of","json",url],capture_output=True,text=True,timeout=35)
        if result.returncode:
            return {"success":False,"reason":"metadata_failed","diagnostics":diagnostics(result)}
        meta=json.loads(result.stdout)
        duration=float(meta["format"]["duration"])
        video=next(s for s in meta["streams"] if s["codec_type"]=="video")
        if not math.isfinite(duration) or duration<20:
            return {"success":False,"reason":"too_short"}
        audio=next((s for s in meta["streams"] if s["codec_type"]=="audio"),None)
        if not audio:
            return {"success":False,"reason":"missing_audio","duration":duration}
        checks=[]
        details=[]
        for position in (0,int(duration/2),max(0,int(duration)-10)):
            r=subprocess.run(["ffmpeg","-nostdin",*common,"-ss",str(position),"-i",url,"-map","0:v:0","-map","0:a:0","-t","5","-c:v","rawvideo","-threads:v","1","-c:a","pcm_s16le","-f","framehash","pipe:1"],capture_output=True,text=True,timeout=45)
            frames=[s for s in r.stdout.splitlines() if s and not s.startswith("#")]
            details.append(dict(position=position,video_frames=sum(s.split(",")[0].strip()=="0" for s in frames),audio_frames=sum(s.split(",")[0].strip()=="1" for s in frames),**diagnostics(r)))
            checks.append(r.returncode==0 and not r.stderr.strip() and any(s.split(",")[0].strip()=="0" for s in frames) and any(s.split(",")[0].strip()=="1" for s in frames))
        return dict(success=all(checks),start_ok=checks[0],midpoint_ok=checks[1],end_ok=checks[2],duration=duration,width=video.get("width"),height=video.get("height"),codec=video.get("codec_name"),audio_codec=audio.get("codec_name"),checks=details)
    except (OSError,ValueError,KeyError,StopIteration,subprocess.TimeoutExpired) as e:
        return {"success":False,"reason":"probe_exception","error_type":type(e).__name__}

def retryable(result):
    """Retry interrupted transfers only. Keep the same URL and all original checks."""
    if result.get("success"):
        return False
    details = [result.get("diagnostics") or {}, *(result.get("checks") or [])]
    signs = {s for d in details for s in d.get("signatures", [])}
    if signs & {"http_403","http_404","http_429","permission","protocol"}:
        return False
    return (result.get("error_type")=="TimeoutExpired" or
            bool(signs & {"range","http_5xx","dns"}))


def pilot_test_eligible(row):
    """Legacy catalog test permission is distinct from publication approval."""
    from vod_year_policy import release_year
    if row.get("diagnostic_test_authorized") is not True or not row.get("source") or excluded_vod(row):
        return False
    return bool(row.get("test_clip") or release_year(row.get("year")) is not None)

def checked_pilot(row, retry_available):
    first = probe(row)
    if (not retry_available or row.get("diagnostic_test_authorized") is not True
            or row.get("test_clip") or not retryable(first)):
        return first
    time.sleep(5)
    return dict(probe(row), first_attempt=first)


def main():
    rows=json.loads((ROOT/"data/vod_catalog.json").read_text())["entries"]
    rows=[r for r in rows if not excluded_vod(r)]
    results={}
    passed=[]
    retry_available=True
    for row in rows:
        if not pilot_test_eligible(row):
            continue
        result=checked_pilot(row,retry_available)
        if "first_attempt" in result:
            retry_available=False
        time.sleep(3)
        results[row["id"]]=result
        if result["success"]:
            low,high=(1200,10800) if row["kind"]=="serie" else (2400,18000)
            if low<=result.get("duration",0)<=high:
                passed.append(row)
    # Retain previous successes only when the exact reviewed ID and URL remain approved.
    state_path=ROOT/"data/vod_last_good.json"
    previous=json.loads(state_path.read_text()) if state_path.exists() else {}
    current={r["id"]:r for r in rows if r.get("approved") is True and pilot_test_eligible(r)}
    retained=[current[k] for k,v in previous.items() if k in current and not results.get(k,{}).get("success") and current[k]["url"]==v and k not in {r["id"] for r in passed}]
    from vod_year_policy import release_year
    delivery=sorted((r for r in passed+retained if r.get("approved") is True and release_year(r.get("year")) is not None and not r.get("test_clip")),key=lambda r:(-release_year(r["year"]),r.get("series_id",""),r.get("season",0),r.get("episode",0),r["id"]))
    atomic_write(state_path,json.dumps({r["id"]:r["url"] for r in delivery},indent=2)+"\n")
    for kind,name in (("movie","movies-test.m3u"),("serie","series-test.m3u")):
        atomic_write(ROOT/name,render(delivery,kind))
    atomic_write(ROOT/"vod-test.m3u",render(delivery,"movie")+render(delivery,"serie").split("\n",1)[1])
    report={"tested":len(results),"passed":len(passed),"retained_unverified":len(retained),"delivered":len(delivery),"technical_pass_without_publication_approval":sum(r.get("approved") is not True for r in passed),"results":results}
    atomic_write(ROOT/"data/vod_pilot_health.json",json.dumps(report,indent=2)+"\n")
    print(json.dumps({"vod_pilot":report}))
if __name__=="__main__":
    main()
