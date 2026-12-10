"""Bounded sustained playback checks separate from short probe history."""
import concurrent.futures
import datetime as dt
import hashlib
import json
import subprocess
import threading
import re
import tempfile
import time
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit

ROOT=Path(__file__).resolve().parents[1]
DURATION=120
LIMIT=12
WORKERS=4
IRAN_DURATION=300
IRAN_LIMIT=4

def is_iran(row):
    return row.get('country')=='IR' or str(row.get('channel_id') or '').endswith('.ir')


def evaluate(stdout, exit_code, duration=DURATION):
    progress=[]
    for line in stdout.splitlines():
        if line.startswith("out_time_us="):
            try:
                progress.append(int(line.split("=",1)[1])/1e6)
            except ValueError:
                pass
    media=max(progress,default=0)
    ended="progress=end" in stdout
    return dict(success=exit_code==0 and ended and media>=duration-2,
                media_seconds=round(media,2),exit_code=exit_code,completed=ended)

def playback_metrics(samples, elapsed, duration=DURATION):
    """Measure wall-clock gaps between advances of the decoded media clock."""
    advances=[]
    highest=-1
    for wall,media in samples:
        if media>highest+0.1:
            advances.append(wall)
            highest=media
    gaps=[b-a for a,b in zip(advances,advances[1:])]
    if advances:
        gaps.append(max(0,elapsed-advances[-1]))
    return dict(startup_seconds=round(advances[0],2) if advances else None,
                longest_progress_gap=round(max(gaps,default=elapsed),2),
                realtime_ok=bool(advances) and elapsed>=duration-3
                    and advances[0]<=30 and max(gaps,default=elapsed)<=12)

def check(url,duration=DURATION):
    start=time.monotonic()
    samples=[]
    lines=[]
    try:
        with tempfile.TemporaryFile(mode="w+b") as errors:
            p=subprocess.Popen(["ffmpeg","-nostdin","-v","info","-protocol_whitelist","http,https,tcp,tls",
                "-rw_timeout","10000000","-re","-i",url,"-map","0:v:0","-map","0:a:0",
                "-vf","freezedetect=n=-60dB:d=5","-t",str(duration),
                "-progress","pipe:1","-stats_period","1","-nostats","-f","null","-"],
                stdout=subprocess.PIPE,stderr=errors,text=True,bufsize=1)
            def read_progress():
                for line in p.stdout:
                    lines.append(line)
                    if line.startswith("out_time_us="):
                        try:
                            samples.append((time.monotonic()-start,int(line.split("=",1)[1])/1e6))
                        except ValueError:
                            pass
            reader=threading.Thread(target=read_progress,daemon=True)
            reader.start()
            timed_out=False
            try:
                p.wait(timeout=duration+(90 if duration==IRAN_DURATION else 60))
            except subprocess.TimeoutExpired:
                timed_out=True
                p.kill()
                p.wait()
            reader.join()
            p.stdout.close()
            elapsed=time.monotonic()-start
            errors.seek(0)
            log=errors.read().decode(errors="replace")
            result=evaluate("".join(lines),p.returncode,duration)
            metrics=playback_metrics(samples,elapsed,duration)
            result.update(metrics)
            freezes=[float(x) for x in re.findall(r"lavfi\.freezedetect\.freeze_duration: ([0-9.]+)",log)]
            starts=len(re.findall(r"lavfi\.freezedetect\.freeze_start:",log))
            result.update(freeze_events=starts,max_completed_freeze_seconds=max(freezes,default=0),
                          freeze_review=starts>0,timeout=timed_out,method="realtime_v2",duration=duration)
            result["success"]=result["success"] and metrics["realtime_ok"] and not timed_out and (duration!=IRAN_DURATION or not starts)
    except OSError:
        result=dict(success=False,error="process_error",method="realtime_v2",duration=duration)
    result["elapsed_seconds"]=round(time.monotonic()-start,2)
    return result

def choose(rows, passed, prior, observations, limit=LIMIT):
    tv={h:o["status"] for o in observations if o.get("identity_exact") for h in o.get("stream_hashes",[])}
    now=dt.datetime.now(dt.timezone.utc)
    candidates=[]
    for r in rows:
        h=hashlib.sha256(r["url"].encode()).hexdigest()
        if h not in passed:
            continue
        old=prior.get(h)
        if old and old.get("method")=="realtime_v2" and old.get("duration",DURATION)>=(IRAN_DURATION if is_iran(r) else DURATION) and (now-dt.datetime.fromisoformat(old["checked_at"])).total_seconds()<86400:
            continue
        candidates.append((r,h))
    def key(pair):
        r,h=pair
        state=tv.get(h)
        return (prior.get(h,{}).get("method")=="realtime_v2",0 if state in ("stalled","no_playback") else 1 if state=="played" else 2,
                prior.get(h,{}).get("checked_at",""),r.get("priority","P3"),h)
    hosts=Counter()
    out=[]
    ordered=sorted(candidates,key=key)
    iran_count=0
    for r,h in [pair for pair in ordered if is_iran(pair[0])]+[pair for pair in ordered if not is_iran(pair[0])]:
        if len(out)>=limit:
            break
        if is_iran(r) and iran_count>=IRAN_LIMIT:
            continue
        host=urlsplit(r["url"]).hostname
        if hosts[host]>=3:
            continue
        hosts[host]+=1
        out.append((r,h))
        iran_count+=int(is_iran(r))
        if len(out)>=limit:
            break
    return out

def run_stability(rows,db):
    db.execute("CREATE TABLE IF NOT EXISTS stability_checks(id INTEGER PRIMARY KEY,url_hash TEXT,checked_at TEXT,success INTEGER,result TEXT)")
    passed={r[0] for r in db.execute("SELECT DISTINCT s.url_hash FROM streams s JOIN checks c ON s.id=c.stream_id WHERE c.success=1")}
    prior={}
    for h,t,ok,raw in db.execute("SELECT url_hash,checked_at,success,result FROM stability_checks ORDER BY checked_at,id"):
        prior[h]=dict(checked_at=t,success=bool(ok),method=json.loads(raw).get("method"),duration=json.loads(raw).get("duration",DURATION))
    observations=json.loads((ROOT/"data/tv_observations.json").read_text())["observations"]
    batch=choose(rows,passed,prior,observations)
    results=[]
    with concurrent.futures.ThreadPoolExecutor(max_workers=WORKERS) as pool:
        for (_,h),result in zip(batch,pool.map(lambda pair:check(pair[0]["url"],IRAN_DURATION if is_iran(pair[0]) else DURATION),batch)):
            t=dt.datetime.now(dt.timezone.utc).isoformat()
            db.execute("INSERT INTO stability_checks(url_hash,checked_at,success,result) VALUES(?,?,?,?)",(h,t,int(result["success"]),json.dumps(result)))
            prior[h]=dict(checked_at=t,success=result["success"],method=result.get("method"),duration=result.get("duration",DURATION))
            results.append(dict(url_hash=h,**result))
    report=dict(iran_duration=IRAN_DURATION,iran_tested=sum(r.get("duration")==IRAN_DURATION for r in results),iran_passed=sum(r.get("duration")==IRAN_DURATION and r["success"] for r in results),duration=DURATION,tested=len(results),successful=sum(r["success"] for r in results),historical_tested=len(prior),latest_successful=sum(r["success"] for r in prior.values()),results=results)
    (ROOT/"reports/stability_summary.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps({"stability":report}))
