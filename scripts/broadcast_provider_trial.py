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

def inspect(url):
    try:
        req=urllib.request.Request(url,headers={"Accept":"application/json","User-Agent":"Global-IPTV-Hub-schedule-metadata-trial/1.0"})
        with urllib.request.urlopen(req,timeout=20) as response:
            body=response.read(MAX_BYTES+1)
            status=response.status
        if len(body)>MAX_BYTES:
            return {"status":"size_limit","http_status":status}
        data=json.loads(body)
        return {"status":"json_received","http_status":status,"bytes":len(body),"schema":shape(data)}
    except urllib.error.HTTPError as exc:
        return {"status":"http_error","http_status":exc.code}
    except (ValueError, OSError) as exc:
        return {"status":"unavailable","error_type":type(exc).__name__}

def main():
    report={name:inspect(url) for name,url in PROVIDERS.items()}
    path=Path("reports/broadcast_provider_trial.json")
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps({name:row["status"] for name,row in report.items()}))

if __name__=="__main__":
    main()
