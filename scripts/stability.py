"""Bounded sustained playback checks separate from short probe history."""
import concurrent.futures
import datetime as dt
import hashlib
import json
import subprocess
import time
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit

ROOT=Path(__file__).resolve().parents[1]
DURATION=120
LIMIT=12
WORKERS=4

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

def check(url):
    start=time.monotonic()
    try:
        p=subprocess.run(["ffmpeg","-nostdin","-v","error","-protocol_whitelist","http,https,tcp,tls",
            "-rw_timeout","10000000","-i",url,"-map","0:v:0","-map","0:a:0","-t",str(DURATION),
            "-progress","pipe:1","-nostats","-f","null","-"],capture_output=True,text=True,timeout=180)
        result=evaluate(p.stdout,p.returncode)
        result["error_lines"]=sum(bool(x.strip()) for x in p.stderr.splitlines())
        if result["error_lines"]:
            result["success"]=False
    except subprocess.TimeoutExpired as e:
        stdout=e.stdout or ""
        if isinstance(stdout,bytes):
            stdout=stdout.decode(errors="replace")
        result=evaluate(stdout,-1)
        result["timeout"]=True
    except OSError:
        result=dict(success=False,error="process_error")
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
        if old and (now-dt.datetime.fromisoformat(old["checked_at"])).total_seconds()<86400:
            continue
        candidates.append((r,h))
    def key(pair):
        r,h=pair
        state=tv.get(h)
        return (h in prior,0 if state in ("stalled","no_playback") else 1 if state=="played" else 2,
                prior.get(h,{}).get("checked_at",""),r.get("priority","P3"),h)
    hosts=Counter()
    out=[]
    for r,h in sorted(candidates,key=key):
        host=urlsplit(r["url"]).hostname
        if hosts[host]>=3:
            continue
        hosts[host]+=1
        out.append((r,h))
        if len(out)>=limit:
            break
    return out

def run_stability(rows,db):
    db.execute("CREATE TABLE IF NOT EXISTS stability_checks(id INTEGER PRIMARY KEY,url_hash TEXT,checked_at TEXT,success INTEGER,result TEXT)")
    passed={r[0] for r in db.execute("SELECT DISTINCT s.url_hash FROM streams s JOIN checks c ON s.id=c.stream_id WHERE c.success=1")}
    prior={}
    for h,t,ok in db.execute("SELECT url_hash,checked_at,success FROM stability_checks ORDER BY checked_at,id"):
        prior[h]=dict(checked_at=t,success=bool(ok))
    observations=json.loads((ROOT/"data/tv_observations.json").read_text())["observations"]
    batch=choose(rows,passed,prior,observations)
    results=[]
    with concurrent.futures.ThreadPoolExecutor(max_workers=WORKERS) as pool:
        for (_,h),result in zip(batch,pool.map(lambda pair:check(pair[0]["url"]),batch)):
            t=dt.datetime.now(dt.timezone.utc).isoformat()
            db.execute("INSERT INTO stability_checks(url_hash,checked_at,success,result) VALUES(?,?,?,?)",(h,t,int(result["success"]),json.dumps(result)))
            prior[h]=dict(checked_at=t,success=result["success"])
            results.append(dict(url_hash=h,**result))
    report=dict(duration=DURATION,tested=len(results),successful=sum(r["success"] for r in results),historical_tested=len(prior),latest_successful=sum(r["success"] for r in prior.values()),results=results)
    (ROOT/"reports/stability_summary.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps({"stability":{k:v for k,v in report.items() if k!="results"}}))
