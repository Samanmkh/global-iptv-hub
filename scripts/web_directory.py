"""Bounded public directory metadata discovery; no player or media extraction."""
import json
import re
import urllib.request
import urllib.error
from html.parser import HTMLParser
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlsplit
from identity import normalize
from validate_sources import ROOT

LIMIT=2*1024*1024
class DirectoryParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.labels=set()
        self.anchor=None
        self.heading=None
    def handle_starttag(self,tag,attrs):
        attrs=dict(attrs)
        if tag in ("h2","h3","h4"):
            self.heading=[]
        if tag=="img" and attrs.get("alt"):
            self.labels.add(attrs["alt"][:100])
        if tag=="a":
            self.anchor=[]
        if self.anchor is not None and tag=="img":
            self.anchor.append(attrs.get("alt") or "")
    def handle_data(self,data):
        if self.heading is not None:
            self.heading.append(data)
        if self.anchor is not None:
            self.anchor.append(data)
    def handle_endtag(self,tag):
        if tag in ("h2","h3","h4") and self.heading is not None:
            label=" ".join(" ".join(self.heading).split())
            if 1<=len(label)<=100:
                self.labels.add(label)
            self.heading=None
        if tag=="a" and self.anchor is not None:
            label=" ".join(" ".join(self.anchor).split())
            if 1<=len(label)<=100:
                self.labels.add(label)
            self.anchor=None

def matches(html, labels):
    p=DirectoryParser()
    p.feed(html)
    from compare_reference import label_key
    index={label_key(x) for x in p.labels}
    return sorted({x for x in labels if label_key(x) in index})

def check(source, labels):
    out=dict(source_id=source["id"],status="error",matched_labels=[])
    try:
        req=urllib.request.Request(source["url"],headers={"User-Agent":"GlobalIPTVHub-directory-metadata/1.0"})
        with urllib.request.urlopen(req,timeout=12) as r:
            if urlsplit(r.geturl()).scheme!="https":
                raise ValueError("non HTTPS response")
            out["http_status"]=r.status
            body=r.read(LIMIT+1)
        if len(body)>LIMIT:
            raise ValueError("size limit")
        out.update(status="ok",matched_labels=matches(body.decode("utf-8",errors="replace"),labels))
    except Exception as exc:
        out["error"]=type(exc).__name__
        if isinstance(exc,urllib.error.HTTPError):
            out["http_status"]=exc.code
        elif isinstance(exc,urllib.error.URLError):
            out["reason_type"]=type(exc.reason).__name__
    return out

def main():
    sources=json.loads((ROOT/"config/sources.yml").read_text())["sources"]
    ids={"parsatv","parsatv_mobile","caspianlive_farsi","irani_live","watream_iran","nikoo_directory","farsitvlive","persian_telebox","fatv","worldtvchannels_iran","livefarsi","persianity","zende_tv","pardeh_tv","iran_live_media","persian_tv_live","iranpro_tv","telewebion","gem_official_channels","persiana_official_channels","gem_official_live","ava_family_viewing","irani_regional_directory","irani_movies_directory","irib_kgkaku_reference","panjere_channel_directory","nikoo_iranian","onetv_reference","afra_official","fouru_official","persiana_official_home","gem_official_gemtv","gem_official_classic","gem_satellite","persiana_official_schedule","oxir_viewing_reference","arax_viewing_reference"}
    ids.update({"ifilm_persian_official","ifilm2_official","kanald_official","trt_tabii_official","mbc_official_channels","mbc_official_about","mbcmax_official"})
    from compare_reference import label_key
    labels=[r["label"] for r in json.loads((ROOT/"data/novin_reference.json").read_text())["iran_rows"] if r["kind"]=="stream_label"]
    labels+=json.loads((ROOT/"data/persian_network_reference.json").read_text())["labels"]
    targets=json.loads((ROOT/"config/channel_expansion_targets.json").read_text())
    labels += [name for group in targets["groups"] for name in group["names"]]
    labels=sorted({label_key(x) for x in labels})
    with ThreadPoolExecutor(max_workers=4) as pool:
        results=list(pool.map(lambda s:check(s,labels),[s for s in sources if s["id"] in ids]))
    report=dict(sources=results,matched_reference_names=len({x for r in results for x in r["matched_labels"]}),note="Visible anchor, image alt and heading metadata only; no playback or publication inference.")
    (ROOT/"reports/web_directory_coverage.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps(dict(sources=len(results),ok=sum(r["status"]=="ok" for r in results),matched_reference_names=report["matched_reference_names"])))
if __name__=="__main__":
    main()
