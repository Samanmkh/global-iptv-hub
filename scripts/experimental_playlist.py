"""Experimental direct-link playlist; user attestation, not independent rights audit."""
import hashlib
import json
from collections import Counter
from pathlib import Path
from playlist_guard import atomic_write
from build_playlist import clean
from discovery_queue import public_candidate

ROOT=Path(__file__).resolve().parents[1]
GROUPS={"P0":"Test - Persian","P1":"Test - Sports","P2":"Test - English","P3":"Test - Other"}

def browsing_group(item, priority):
    if not item:
        return GROUPS.get(priority,"Test - Other")
    country=str(item.get("country") or "UNKNOWN").upper()
    persian=priority=="P0" or bool(set(item.get("languages") or []) & {"fas","pes"})
    network=str(item.get("network") or "").strip()
    if persian and network.casefold() in {"gem","persiana","ava"}:
        return "IR - "+network+" Group"
    from group_channels import TOPICS
    categories=set(item.get("categories") or [])
    if persian:
        cid=str(item.get("channel_id") or "").casefold()
        national={"irib1.ir","irib2.ir","irib3.ir","irib4.ir","irib5.ir","irib6.ir","nasim.ir","tamasha.ir","iribmostanad.ir","iribomid.ir","ifilmpersian.ir","varzeshtv.ir"}
        if cid in national:
            return "IR - National"
        if "local" in categories and country=="IR":
            return "IR - Regional"
    if not persian and (item.get("football_candidate") or "football" in categories):
        return "Football - English" if "eng" in (item.get("languages") or []) else "Football - International"
    prefix="IR" if persian else country
    for c in ("football","sports","news","movies","series","documentary","kids","music","entertainment","general"):
        if c in categories:
            return prefix+" - "+TOPICS[c]
    if persian and country!="IR" and country!="UNKNOWN":
        return "IR - Persian International"
    return prefix+" - General"

def build(rows, db, inventory, authorized, tv=None, stability=None, grouped=False):
    tv=tv or {}
    stability=stability or {}
    if authorized is not True:
        raise ValueError("Project owner authorization required")
    seen=set()
    names={}
    metadata={}
    for item in inventory:
        cid=item.get("channel_id")
        if cid:
            for h in item.get("streams",{}):
                names[(cid,h)]=item.get("name") or cid
                metadata[(cid,h)]=item
    history={sid:h for sid,h in db.execute("SELECT s.id,s.url_hash FROM streams s JOIN checks c ON s.id=c.stream_id WHERE c.success=1 GROUP BY s.id,s.url_hash")}
    latest={}
    for sid,ok,result in db.execute("SELECT stream_id,success,result FROM checks ORDER BY checked_at,id"):
        latest[sid]=(bool(ok),json.loads(result))
    out=[]
    for row in rows:
        url=row["url"]
        h=hashlib.sha256(url.encode()).hexdigest()
        if h in seen or history.get(row["id"])!=h:
            continue
        if not public_candidate({"url":url},{"channel_id":row.get("channel_id")}):
            continue
        seen.add(h)
        cid=row.get("channel_id")
        ok,result=latest[row["id"]]
        group=GROUPS.get(row.get("priority"),"Test - Other") if cid else "Test - Unidentified"
        if grouped and cid:
            group=browsing_group(metadata.get((cid,h)),row.get("priority"))
        if not ok or tv.get(h) in ("stalled","no_playback") or stability.get(h) is False:
            group="Test - Recheck"
        name=clean(names.get((cid,h)) or cid or "Unknown "+h[:10])
        name+=" ["+h[:8]+"]"
        out.append((group,name,url,h,ok))
    out.sort()
    return out,dict(ever_successful=len(history),included=len(out),latest_success=sum(r[4] for r in out),groups=dict(Counter(r[0] for r in out)),not_recovered=len(set(history.values())-seen))

def render(rows):
    lines=["#EXTM3U"]
    for group,name,url,h,_ in rows:
        lines.extend([f'#EXTINF:-1 tvg-id="{h}" group-title="{group}",{name}',url])
    return "\n".join(lines)+"\n"

def publish_test(rows,db):
    policy=json.loads((ROOT/"config/test_playlist_policy.json").read_text())
    inventory=json.loads((ROOT/"reports/channel_inventory.json").read_text())
    observations=json.loads((ROOT/"data/tv_observations.json").read_text())["observations"]
    tv={h:o["status"] for o in observations if o.get("identity_exact") for h in o.get("stream_hashes",[])}
    stability={h:bool(ok) for h,ok in db.execute("SELECT url_hash,success FROM stability_checks ORDER BY checked_at,id")}
    output,report=build(rows,db,inventory,policy.get("owner_authorized"),tv,stability,grouped=True)
    stable=[r for r in output if r[4] and stability.get(r[3]) is True and tv.get(r[3]) not in ("stalled","no_playback")]
    atomic_write(ROOT/"global-stable-test.m3u",render(stable))
    report["stable_test_count"]=len(stable)
    atomic_write(ROOT/"global-test.m3u",render(output))
    report["rights_basis"]="Project owner attestation; not independently verified"
    report["path"]="global-test.m3u"
    (ROOT/"reports/test_playlist_summary.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps({"test_playlist":report}))
