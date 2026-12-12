"""One-shot public schedule API schema check; no playback, raw data retention or credentials."""
import json
import urllib.request
import urllib.error
from pathlib import Path

PROVIDERS = {
    "Timezone Football": "https://timezone.football/api/v1/watch.json",
    "Live2Sport": "https://live2sport.com/api/v1/matches",
}
MAX_BYTES = 4 * 1024 * 1024

def shape(value, depth=0):
    if depth >= 4:
        return type(value).__name__
    if isinstance(value, dict):
        return {str(k)[:80]: shape(v, depth+1) for k,v in list(value.items())[:30]}
    if isinstance(value, list):
        return {"count":len(value),"sample_schema":shape(value[0],depth+1) if value else None}
    return type(value).__name__

def coverage(data, targets):
    from collections import Counter
    def norm(s):
        return " ".join(str(s or "").casefold().split())
    targets_by_name={norm(x):x for x in targets}
    competitions={c.get("slug"):c.get("name") for c in data.get("competitions",[])
                  if isinstance(c,dict) and isinstance(c.get("slug"),str)}
    rows=[m for m in data.get("matches",[]) if isinstance(m,dict)]
    groups={}
    countries=Counter()
    statuses=Counter()
    for m in rows:
        raw=m.get("competition")
        name=competitions.get(raw,raw) if isinstance(raw,str) else ""
        name=str(name or "unknown")
        g=groups.setdefault(name,{"matches":0,"with_tv":0,"country_listings":0,"target_exact":norm(name) in targets_by_name})
        g["matches"]+=1
        tv=m.get("tv")
        keys=[k for k,v in tv.items() if isinstance(k,str) and isinstance(v,str) and v.strip()] if isinstance(tv,dict) else []
        g["with_tv"]+=bool(keys)
        g["country_listings"]+=len(keys)
        countries.update(keys)
        statuses.update([str(m.get("status") or "unknown")])
    return {"source":"Timezone Football","source_url":PROVIDERS["Timezone Football"],
            "generated":data.get("generated"),"matches":len(rows),
            "with_tv":sum(g["with_tv"] for g in groups.values()),
            "competitions":groups,"countries_with_nonempty_tv":dict(countries),
            "statuses":dict(statuses),
            "exact_target_overlap":sorted(targets_by_name[norm(k)] for k in groups if norm(k) in targets_by_name),
            "target_count":len(targets),"note":"Nonempty TV fields only; not verified live, distinct broadcaster counts, audio language, rights or playback. Exact competition names only."}

def inspect(url, targets=None):
    try:
        req=urllib.request.Request(url,headers={"Accept":"application/json","User-Agent":"Global-IPTV-Hub-schedule-metadata-trial/1.0"})
        with urllib.request.urlopen(req,timeout=20) as response:
            body=response.read(MAX_BYTES+1)
            status=response.status
        if len(body)>MAX_BYTES:
            return {"status":"size_limit","http_status":status}
        data=json.loads(body)
        result={"status":"json_received","http_status":status,"bytes":len(body),"schema":shape(data)}
        if targets is not None and isinstance(data,dict):
            result["coverage"]=coverage(data,targets)
        return result
    except urllib.error.HTTPError as exc:
        return {"status":"http_error","http_status":exc.code}
    except (ValueError, OSError) as exc:
        return {"status":"unavailable","error_type":type(exc).__name__}

def main():
    targets=json.loads(Path("config/football_discovery.json").read_text())["competitions"]
    report={"Timezone Football":inspect(PROVIDERS["Timezone Football"],targets)}
    path=Path("reports/broadcast_provider_trial.json")
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps({name:row["status"] for name,row in report.items()}))

if __name__=="__main__":
    main()
