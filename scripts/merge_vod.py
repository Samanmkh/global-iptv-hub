"""Idempotently attach verified VOD entries to the existing experimental live URL."""
import re
from pathlib import Path
from playlist_guard import atomic_write

ROOT=Path(__file__).resolve().parents[1]
TYPE=re.compile(r'\btvg-type="(live|movie|serie)"')

def entries(text):
    lines=text.splitlines()
    if not lines or not lines[0].startswith("#EXTM3U"):
        raise ValueError("Missing M3U header")
    body=[line for line in lines[1:] if line.strip()]
    if len(body)%2:
        raise ValueError("Unexpected playlist structure")
    pairs=list(zip(body[::2],body[1::2]))
    if any(not a.startswith("#EXTINF:") or not b.startswith(("https://","http://")) for a,b in pairs):
        raise ValueError("Unexpected playlist entry")
    return lines[0],pairs

def merge(live,vod):
    header,existing=entries(live)
    _,incoming=entries(vod)
    result=[]
    for a,b in existing:
        m=TYPE.search(a.split(",",1)[0])
        if m and m.group(1) in ("movie","serie"):
            continue
        if not m:
            a=a.replace("#EXTINF:-1 ","#EXTINF:-1 tvg-type=\"live\" ",1)
        result.extend((a,b))
    for a,b in incoming:
        m=TYPE.search(a.split(",",1)[0])
        if not m or m.group(1) not in ("movie","serie"):
            raise ValueError("Unexpected VOD type")
        result.extend((a,b))
    return "\n".join([header,*result])+"\n"

def main():
    live=ROOT/"global-test.m3u"
    vod=ROOT/"vod-test.m3u"
    if not vod.exists():
        return
    atomic_write(live,merge(live.read_text(encoding="utf-8"),vod.read_text(encoding="utf-8")))

if __name__=="__main__":
    main()
