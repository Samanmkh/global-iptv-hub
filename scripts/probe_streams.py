"""Bounded playback pilot for manually reviewed public streams; synthetic self-test."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from ranking import rank
from scheduling import plan
import datetime as dt
import hashlib
import json
import re
import sqlite3
import subprocess
import tempfile
import time
from pathlib import Path
from urllib.parse import urlsplit

ROOT=Path(__file__).resolve().parents[1]
DB=ROOT/"data/health.sqlite"
MAX_PROBES=200
MAX_WORKERS=5

def run(args, timeout):
    return subprocess.run(args, capture_output=True, text=True, timeout=timeout, check=False)

def run_framehash(args, timeout):
    """Measure arrival of first decoded audio and video rows at the runner."""
    import threading
    started=time.monotonic()
    first={}
    lines=[]
    with tempfile.TemporaryFile(mode="w+t") as errors:
        with subprocess.Popen(args,stdout=subprocess.PIPE,stderr=errors,text=True,bufsize=1) as proc:
            def drain():
                for line in proc.stdout:
                    lines.append(line)
                    if not line.startswith("#"):
                        fields=line.split(",")
                        if len(fields)>=6 and fields[0].strip() in ("0","1"):
                            first.setdefault(fields[0].strip(),round((time.monotonic()-started)*1000))
            reader=threading.Thread(target=drain,daemon=True)
            reader.start()
            try:
                proc.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
                reader.join()
                raise
            reader.join()
            errors.seek(0)
            result=subprocess.CompletedProcess(args,proc.returncode,"".join(lines),errors.read())
    return result,max(first.values()) if len(first)==2 else None

def error_diagnostics(stderr, returncode):
    text=stderr.lower()
    patterns={"timestamp":("non-monoton","timestamp","invalid dts","invalid pts"),
        "corrupt_data":("corrupt","invalid data","error while decoding"),
        "network":("connection","http error","timed out","i/o error"),
        "codec":("decoder","codec","nal unit","missing picture")}
    # Fixed labels only; never persist arbitrary FFmpeg stderr (may contain URLs).
    detail_patterns={
        "timestamp_order":("non-monoton", "non monoton", "dts out of order"),
        "timestamp_missing":("timestamps are unset", "no pts", "invalid dts", "invalid pts"),
        "decode_damage":("concealing", "error while decoding", "corrupt", "invalid nal"),
        "hls_segment":("failed to open segment", "error when loading first segment", "failed to reload playlist"),
        "muxer_output":("error writing trailer", "error muxing a packet", "error submitting a packet to the muxer"),
        "audio_parameters":("channel layout", "sample rate", "audio parameters"),
        "video_parameters":("pixel format", "picture size", "video parameters"),
        "input_invalid":("invalid data found", "could not find codec parameters"),
        "network_io":("connection refused", "connection reset", "i/o error", "timed out"),
    }
    details=set()
    for line in stderr.lower().splitlines():
        if not line.strip():
            continue
        if re.fullmatch(r"(?:\[(?:null|h264) @ 0x[0-9a-f]+\]\s*)?non-existing sps \d+ referenced in buffering period", line.strip()):
            details.add("h264_buffering_sps")
            continue
        matched={key for key,terms in detail_patterns.items() if any(term in line for term in terms)}
        details.update(matched or {"unclassified_line"})
    return dict(exit_code=returncode,error_lines=sum(bool(x.strip()) for x in stderr.splitlines()),
        error_classes=sorted(k for k,terms in patterns.items() if any(t in text for t in terms)) or (["other"] if text.strip() else []),
        error_details=sorted(details))

def probe(url, local=False, *, metadata_fallback=False):
    started=time.monotonic()
    protocols="file" if local else "http,https,tcp,tls"
    common=["-v","error","-protocol_whitelist",protocols]
    result={"success":False,"video":False,"audio":False}
    try:
        p=run(["ffprobe",*common,"-rw_timeout","8000000","-analyzeduration","5000000","-probesize","5000000","-show_streams","-show_format","-of","json",url],20)
        result["metadata_ms"]=round((time.monotonic()-started)*1000)
        if p.returncode:
            diagnostics = error_diagnostics(p.stderr, p.returncode)
            if not metadata_fallback:
                result.update(diagnostics)
                result["error"] = "metadata_failed"
                return result
            result["metadata_diagnostics"] = diagnostics
        metadata = {} if p.returncode else json.loads(p.stdout)
        streams=metadata.get("streams",[])
        video=next((s for s in streams if s.get("codec_type")=="video" and not s.get("disposition",{}).get("attached_pic")),{})
        audio=next((s for s in streams if s.get("codec_type")=="audio"),{})
        result.update(width=video.get("width"),height=video.get("height"),video_codec=video.get("codec_name"),audio_codec=audio.get("codec_name"),fps=video.get("avg_frame_rate"))
        # Observed format hints only; never infer LG playback from these fields.
        result["transport_profile"]={"container":metadata.get("format",{}).get("format_name"),
            "video_profile":video.get("profile"),"video_level":video.get("level"),
            "pixel_format":video.get("pix_fmt"),"field_order":video.get("field_order"),
            "video_time_base":video.get("time_base"),"audio_profile":audio.get("profile"),
            "audio_sample_rate":audio.get("sample_rate"),"audio_channels":audio.get("channels"),
            "audio_time_base":audio.get("time_base")}

        # Track declarations are hints, not speech recognition.
        result["audio_language_tags"]=sorted({v.lower() for track in streams if track.get("codec_type")=="audio" for v in [track.get("tags",{}).get("language","")] if isinstance(v,str) and v.isascii() and v.isalpha() and len(v) in (2,3) and v.lower()!="und"})
        if not result.get("metadata_diagnostics") and (not video or not audio):
            result["error"]="missing_av_stream"
            return result
        # Frame hashes demonstrate that frames from both streams were actually decoded.
        p,startup_ms=run_framehash(["ffmpeg","-nostdin",*common,"-rw_timeout","8000000","-i",url,"-map","0:V:0","-map","0:a:0","-t","8","-flush_packets","1","-f","framehash","-"],30)
        frames=[x.split(",") for x in p.stdout.splitlines() if x and not x.startswith("#")]
        # Exact decoded frame hashes can corroborate identical content, never identity.
        # Retain only bounded hash samples, not copyrighted frames or audio.
        from content_evidence import sample_hashes
        result["content_evidence"]=sample_hashes(frames)
        result["video_frames"]=sum(x[0].strip()=="0" for x in frames)
        result["audio_frames"]=sum(x[0].strip()=="1" for x in frames)
        result["video"]=result["video_frames"]>0
        result["audio"]=result["audio_frames"]>0
        result.update(error_diagnostics(p.stderr,p.returncode))
        decoded = p.returncode == 0 and result["video"] and result["audio"]
        warning_only = result["error_details"] == ["h264_buffering_sps"]
        result["success"] = decoded and (not p.stderr.strip() or warning_only)
        if decoded and warning_only:
            result["decode_observation"] = "decoded_av_with_h264_buffering_warning"
        if result["success"]:
            from ranking import decoded_frame_rate
            result["measured_fps"]=decoded_frame_rate(p.stdout)
            result["startup_ms"]=startup_ms
        else:
            result["error"]="decode_failed"
    except subprocess.TimeoutExpired:
        result["error"]="timeout"
    except (ValueError,OSError):
        result["error"]="probe_error"
    finally:
        result["elapsed_ms"]=round((time.monotonic()-started)*1000)
    return result

def eligible(row):
    u=urlsplit(row.get("url",""))
    return (row.get("status") in ("approved","test_only") and row.get("public_access") is True
        and row.get("unencrypted") is True and bool(row.get("review_evidence"))
        and u.scheme=="https" and bool(u.hostname) and not u.username and not u.password
        and not u.query and not u.fragment)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--self-test",action="store_true")
    parser.add_argument("--limit",type=int,choices=range(1,MAX_PROBES+1),default=20)
    args=parser.parse_args()
    if args.self_test:
        with tempfile.TemporaryDirectory() as tmp:
            path=str(Path(tmp)/"fixture.mp4")
            p=run(["ffmpeg","-v","error","-f","lavfi","-i","testsrc2=size=320x180:rate=25","-f","lavfi","-i","sine=frequency=440:sample_rate=48000","-t","9","-c:v","mpeg4","-c:a","aac",path],30)
            if p.returncode:
                raise SystemExit("Fixture creation failed")
            result=probe(path,local=True)
            print(json.dumps({"synthetic_test":result}))
            if not result["success"]:
                raise SystemExit("Synthetic playback test failed")
        return
    from live_review_registry import load_review_streams
    rows=load_review_streams(ROOT)
    runtime=ROOT/"reports/runtime_probe_candidates.json"
    if runtime.exists():
        rows+=json.loads(runtime.read_text())["streams"]
        runtime.unlink()
    selected=[]
    seen=set()
    for r in rows:
        if eligible(r) and r['url'] not in seen:
            selected.append(r)
            seen.add(r['url'])
    selected.sort(key=lambda r: (r.get("priority","P3"),r["id"]))
    DB.parent.mkdir(exist_ok=True)
    with sqlite3.connect(DB) as db:
        db.executescript("""CREATE TABLE IF NOT EXISTS streams(id TEXT PRIMARY KEY, channel_id TEXT, url_hash TEXT, priority TEXT, evidence TEXT);
        CREATE TABLE IF NOT EXISTS checks(id INTEGER PRIMARY KEY, stream_id TEXT, checked_at TEXT, success INTEGER, result TEXT);
        CREATE INDEX IF NOT EXISTS checks_stream_time ON checks(stream_id,checked_at);""")
        for row in selected:
            h=hashlib.sha256(row["url"].encode()).hexdigest()
            prior=db.execute("SELECT url_hash FROM streams WHERE id=?",(row["id"],)).fetchone()
            if prior and prior[0]!=h:
                raise ValueError("Changed URL requires a new stream ID")
            db.execute("INSERT OR REPLACE INTO streams VALUES(?,?,?,?,?)",(row["id"],row.get("channel_id"),h,row.get("priority","P3"),row["review_evidence"]))
        latest={}
        for sid,checked,success in db.execute("SELECT stream_id,checked_at,success FROM checks ORDER BY checked_at,id"):
            latest[sid]=dict(checked_at=checked,success=bool(success))
        for sid,count in db.execute("SELECT stream_id,SUM(success) FROM checks GROUP BY stream_id"):
            latest[sid]["successes"]=count or 0
        from media_recency import fresh_preferences, eligible_media_ids
        recent_media=set()
        try:
            snapshot=json.loads((ROOT/"data/media_recency.json").read_text())
            inventory=json.loads((ROOT/"reports/channel_inventory.json").read_text())
            allowed=eligible_media_ids(inventory)
            recent_media={key for key in fresh_preferences(snapshot,dt.datetime.now(dt.timezone.utc)) if key[0] in allowed}
        except (OSError,ValueError,TypeError,KeyError):
            pass
        batch,schedule=plan(selected,latest,args.limit,recent_media=recent_media)
        results=[]
        observations_document = json.loads((ROOT/"data/tv_observations.json").read_text())
        lg_observations = observations_document.get("lg_favorites_observations", {})
        def probe_row(row):
            url = row["url"]
            observed = lg_observations.get(hashlib.sha256(url.encode()).hexdigest(), {})
            return probe(url, metadata_fallback=observed.get("status") == "played")

        with ThreadPoolExecutor(max_workers=MAX_WORKERS) as pool:
            for row,result in zip(batch,pool.map(probe_row,batch)):
                db.execute("INSERT INTO checks(stream_id,checked_at,success,result) VALUES(?,?,?,?)",(row["id"],dt.datetime.now(dt.timezone.utc).isoformat(),int(result["success"]),json.dumps(result)))
                url_hash = hashlib.sha256(row["url"].encode()).hexdigest()
                if url_hash in lg_observations:
                    result["lg_observed_status"] = lg_observations[url_hash]["status"]
                results.append(dict(result,id=row["id"],identity_status="metadata_only" if row.get("channel_id") else "unidentified",priority=row.get("priority","P3")))
        history=[dict(id=r[0],attempts=r[1],successes=r[2]) for r in db.execute("SELECT stream_id,COUNT(*),SUM(success) FROM checks GROUP BY stream_id")]
        rankings=[]
        batch_ids={r['id'] for r in batch}
        for row in selected:
            if row['id'] not in latest and row['id'] not in batch_ids:
                continue
            checks=[dict(checked_at=t,success=bool(ok),result=json.loads(result)) for t,ok,result in db.execute("SELECT checked_at,success,result FROM checks WHERE stream_id=? ORDER BY checked_at DESC",(row["id"],))]
            rankings.append(dict(rank(checks),id=row["id"],channel_id=row.get("channel_id"),priority=row.get("priority","P3")))
        rankings.sort(key=lambda r:(r["state"]!="healthy_candidate",-(r["score"] or 0),r["id"]))
    from stability import run_stability
    with sqlite3.connect(DB) as db:
        run_stability(selected,db)
        sustained={h:bool(ok) for h,ok in db.execute("SELECT url_hash,success FROM stability_checks ORDER BY checked_at,id")}
        sustained_dates={h:t for h,t in db.execute("SELECT url_hash,checked_at FROM stability_checks ORDER BY checked_at,id")}
    # Reuse the runtime candidate addresses before the runner discards them.
    from experimental_playlist import publish_test
    with sqlite3.connect(DB) as db:
        publish_test(selected,db)
    report={"technical_test_only_candidates":sum(r.get("status")=="test_only" for r in selected),"technical_test_only_this_run":sum(r.get("status")=="test_only" for r in batch),"technical_test_only_passed":sum(r.get("status")=="test_only" and result["success"] for r,result in zip(batch,results)),"capacity":args.limit,"schedule":schedule,"workers":MAX_WORKERS,"eligible":len(selected),"tested":len(results),"successful":sum(r["success"] for r in results),"results":results,"history":history,"rankings":rankings,"status":"completed" if results else "no_due_candidates","published_streams":0}
    (ROOT/"reports").mkdir(exist_ok=True)
    (ROOT/"reports/health_summary.json").write_text(json.dumps(report,indent=2)+"\n")
    collection = ROOT / "reports/collection_summary.json"
    if collection.exists():
        intake = json.loads(collection.read_text()).get("football_monitor_intake", {})
        results_by_hash = {
            hashlib.sha256(row["url"].encode()).hexdigest(): result
            for row, result in zip(batch, results)
        }
        for feed in intake.get("feeds", []):
            result = results_by_hash.get(feed["url_hash"])
            feed["short_probe"] = (
                "not_selected" if result is None else "passed" if result["success"] else "failed"
            )
            if result and not result["success"]:
                feed["probe_error"] = result.get("error")
        report["football_monitor_intake"] = intake
    # Preview only: group exact channel IDs, keep separate host candidates and no raw URLs.
    from backup_ranking import choose_hosts, reviewed_selection
    observations=json.loads((ROOT/"data/tv_observations.json").read_text())["observations"]
    tv={h:o["status"] for o in observations if o.get("identity_exact") for h in o.get("stream_hashes",[])}
    from collections import defaultdict
    by_id=defaultdict(list)
    row_by_id={r["id"]:r for r in selected}
    for candidate in rankings:
        row=row_by_id[candidate["id"]]
        cid=row.get("channel_id")
        if cid:
            host=urlsplit(row["url"]).hostname or ""
            h=hashlib.sha256(row["url"].encode()).hexdigest()
            by_id[cid].append(dict(candidate,host_key=hashlib.sha256(host.encode()).hexdigest()[:16],stability=sustained.get(h),tv_status=tv.get(h)))
    from ranking import quality_preview
    now=dt.datetime.now(dt.timezone.utc)
    tv_document=json.loads((ROOT/"data/tv_observations.json").read_text())
    tv_date=dt.date.fromisoformat(tv_document["date"])
    tv_fresh=0<=(now.date()-tv_date).days<=14
    quality_groups=defaultdict(list)
    for candidate in rankings:
        row=row_by_id[candidate["id"]]
        if not row.get("channel_id"):
            continue
        h=hashlib.sha256(row["url"].encode()).hexdigest()
        t=sustained_dates.get(h)
        fresh=bool(t and 0<=(now-dt.datetime.fromisoformat(t)).total_seconds()<=48*3600)
        stability=sustained.get(h) if fresh else None
        tv_status=tv.get(h) if tv_fresh or tv.get(h) in ("stalled","no_playback") else None
        q=quality_preview(candidate,stability,tv_status,startup_ms=candidate.get("startup_ms"),measured_fps=candidate.get("measured_fps"))
        host=urlsplit(row["url"]).hostname or ""
        quality_groups[(row["channel_id"],row.get("feed_id") or "")].append(dict(candidate,score=q["score"],quality=q,stability=stability,tv_status=tv_status,host_key=hashlib.sha256(host.encode()).hexdigest()[:16] if host else "",url_hash=h,status=row["status"],feed_id=row.get("feed_id") or ""))
    report["quality_preview"]=[dict(channel_id=cid,feed_id=feed,options=choose_hosts(pool)[:3],candidate_scores=[dict(id=x["id"],**x["quality"]) for x in pool],independent_origins_verified=False) for (cid,feed),pool in sorted(quality_groups.items())]
    origin_path=ROOT/"config/origin_reviews.json"
    origins=json.loads(origin_path.read_text()).get("reviews",{}) if origin_path.exists() else {}
    report["technical_origin_preview"]=[dict(channel_id=cid,feed_id=feed,**reviewed_selection(pool,origins))
        for (cid,feed),pool in sorted(quality_groups.items())]

    backup_preview={}
    for cid,candidates in by_id.items():
        distinct=choose_hosts(candidates)
        backup_preview[cid]={"tested_variants":len(candidates),"latest_success_variants":sum(bool(c.get("latest_success")) for c in candidates),"distinct_success_hosts":len(distinct),"primary_candidate":distinct[0] if distinct else None,"backup_candidates":distinct[1:3]}
    report["backup_preview"]=backup_preview
    report["unidentified"]={"eligible":sum(not r.get("channel_id") for r in selected),"tested_this_run":sum(r["identity_status"]=="unidentified" for r in results),"successful_this_run":sum(r["identity_status"]=="unidentified" and r["success"] for r in results)}
    (ROOT/"reports/health_summary.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report))
if __name__=="__main__":
    main()
