"""Playback and seek checks for reviewed VOD pilots only."""
import json
import subprocess
from pathlib import Path
from urllib.parse import urlsplit
from playlist_guard import atomic_write
from build_vod import render

ROOT=Path(__file__).resolve().parents[1]
HOSTS={"download.blender.org","commons.wikimedia.org"}
def probe(row):
    url=row["url"]
    p=urlsplit(url)
    if p.scheme!="https" or p.hostname not in HOSTS or p.username or p.password or p.query or p.fragment:
        return {"success":False,"reason":"outside_pilot_hosts"}
    common=["-v","error","-protocol_whitelist","http,https,tcp,tls","-rw_timeout","10000000"]
    try:
        result=subprocess.run(["ffprobe",*common,"-show_streams","-show_format","-of","json",url],capture_output=True,text=True,timeout=35)
        if result.returncode:
            return {"success":False,"reason":"metadata_failed"}
        meta=json.loads(result.stdout)
        duration=float(meta["format"]["duration"])
        video=next(s for s in meta["streams"] if s["codec_type"]=="video")
        if duration<20:
            return {"success":False,"reason":"too_short"}
        checks=[]
        for position in (0,int(duration/2)):
            r=subprocess.run(["ffmpeg","-nostdin",*common,"-ss",str(position),"-i",url,"-map","0:v:0","-map","0:a:0","-t","5","-f","framehash","-"],capture_output=True,text=True,timeout=45)
            frames=[s for s in r.stdout.splitlines() if s and not s.startswith("#")]
            checks.append(r.returncode==0 and not r.stderr.strip() and any(s.split(",")[0].strip()=="0" for s in frames) and any(s.split(",")[0].strip()=="1" for s in frames))
        return dict(success=all(checks),start_ok=checks[0],midpoint_ok=checks[1],duration=duration,width=video.get("width"),height=video.get("height"),codec=video.get("codec_name"))
    except (OSError,ValueError,KeyError,StopIteration,subprocess.TimeoutExpired):
        return {"success":False,"reason":"probe_exception"}

def main():
    rows=json.loads((ROOT/"data/vod_catalog.json").read_text())["entries"]
    results={}
    passed=[]
    for row in rows:
        if row.get("approved") is not True:
            continue
        result=probe(row)
        results[row["id"]]=result
        if result["success"]:
            passed.append(row)
    for kind,name in (("movie","movies-test.m3u"),("serie","series-test.m3u")):
        atomic_write(ROOT/name,render(passed,kind))
    atomic_write(ROOT/"vod-test.m3u",render(passed,"movie")+render(passed,"serie").split("\n",1)[1])
    report={"tested":len(results),"passed":len(passed),"results":results}
    atomic_write(ROOT/"data/vod_pilot_health.json",json.dumps(report,indent=2)+"\n")
    print(json.dumps({"vod_pilot":report}))
if __name__=="__main__":
    main()
