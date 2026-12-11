"""Local EPG matching only. Proposals never establish live transmission or rights."""
import datetime as dt
import re
import unicodedata
from football_evidence import timestamp

def normalized(value):
    return " ".join(re.findall(r"[^\W_]+",unicodedata.normalize("NFKC",str(value or "")).casefold()))

def contains(text, phrase):
    return bool(phrase) and (" "+phrase+" ") in (" "+text+" ")

def proposals(matches, programmes, now, limit=100):
    output=[]
    for p in programmes:
        start=timestamp(p.get("start"))
        stop=timestamp(p.get("stop"))
        checked=timestamp(p.get("checked_at"))
        if not start or not stop or not checked or checked>now or now-checked>dt.timedelta(hours=6):
            continue
        if stop<=now or stop<=start or not p.get("channel_id") or not p.get("source_id"):
            continue
        if p.get("mapping_method") not in {"exact_id","source_id_and_exact_name"}:
            continue
        title=normalized(p.get("title"))
        if any(contains(title,x) for x in ("replay","highlights","repeat","classic","best of","بازپخش","خلاصه","tekrar","özet")):
            continue
        candidates=[]
        for m in matches:
            if m.get("status") not in {"TIMED","SCHEDULED","IN_PLAY","PAUSED","EXTRA_TIME","PENALTY_SHOOTOUT"}:
                continue
            kickoff=timestamp(m.get("kickoff_utc"))
            home,away=normalized(m.get("home")),normalized(m.get("away"))
            if not kickoff or not home or not away or home==away or len(home)<4 or len(away)<4:
                continue
            if abs(start-kickoff)>dt.timedelta(minutes=30) or not start-dt.timedelta(minutes=30)<=kickoff<stop:
                continue
            if contains(title,home) and contains(title,away):
                candidates.append(m)
        if len(candidates)!=1:
            continue
        m=candidates[0]
        output.append(dict(match_id=m["id"],kickoff_utc=m["kickoff_utc"],channel_id=p["channel_id"],
            feed_id=p.get("feed_id",""),source_id=p["source_id"],programme_start=p["start"],
            mapping_method=p["mapping_method"],state="epg_proposal_review_required",
            schedule_evidence_reviewed=False,broadcast_verified=False,playback_verified=False,
            commentary_verified=False,access_verified=False))
    unique={(x["match_id"],x["channel_id"],x["feed_id"],x["source_id"],x["programme_start"]):x for x in output}
    rows=sorted(unique.values(),key=lambda x:(x["kickoff_utc"],x["match_id"],x["channel_id"],x["source_id"]))
    return dict(proposals=rows[:limit],total=len(rows),deferred=max(0,len(rows)-limit))
