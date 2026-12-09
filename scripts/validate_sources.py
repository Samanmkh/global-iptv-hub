"""Validate registered source documents, not individual video streams."""
import concurrent.futures as cf
import datetime as dt
import gzip
import io
import json
import re
import time
import urllib.request
import urllib.error
import urllib.parse
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LIMIT = 32 * 1024 * 1024
TIMEOUT = 15

def inspect(body, kind):
    if body.startswith(b'\x1f\x8b'):
        with gzip.GzipFile(fileobj=io.BytesIO(body)) as f:
            body = f.read(LIMIT + 1)
        if len(body) > LIMIT:
            raise ValueError("decompressed size limit")
    text = body.decode("utf-8-sig", errors="replace").strip()
    if not text:
        raise ValueError("empty response")
    if text.startswith("#EXTM3U"):
        if re.search(r"(?m)^#EXT-X-", text):
            return "hls_manifest", 0, "not_channel_playlist"
        lines = text.splitlines()
        count = sum(1 for i, line in enumerate(lines) if line.startswith("#EXTINF:") and next((x.strip() for x in lines[i+1:] if x.strip() and not x.startswith("#")), "").startswith(("http://", "https://")))
        return "m3u", count, "valid" if kind == "m3u" and count else "format_mismatch"
    if text.startswith(("[", "{")):
        data = json.loads(text)
        count = len(data) if isinstance(data, (list, dict)) else 0
        return "json", count, "valid" if kind in ("metadata", "discovery") and count else "format_mismatch"
    if kind == "epg":
        if "<!DOCTYPE" in text.upper() or "<!ENTITY" in text.upper():
            raise ValueError("XML declarations disallowed")
        root = ET.fromstring(text)
        count = len(root.findall("channel"))
        return "xmltv", count, "valid" if root.tag == "tv" and count else "format_mismatch"
    if re.search(r"<(?:!doctype html|html|head|body)\b", text[:4096], re.I):
        return "html", None, "discovery_page" if kind in ("discovery", "broadcaster") else "format_mismatch"
    return "unknown", None, "format_mismatch"

def check(source):
    start = time.monotonic()
    out = {k: source.get(k) for k in ("id", "kind", "priority", "enabled", "rights_status", "related_to", "documentation")}
    out.update(status="error", http_status=None, format=None, entries=None)
    try:
        url = source["url"]
        if urllib.parse.urlsplit(url).scheme not in ("http", "https"):
            raise ValueError("unsupported URL scheme")
        req = urllib.request.Request(url, headers={"User-Agent": "GlobalIPTVHub-source-validator/1.0", "Accept-Encoding": "identity"})
        with urllib.request.urlopen(req, timeout=TIMEOUT) as response:
            out["http_status"] = response.status
            body = response.read(LIMIT + 1)
        if len(body) > LIMIT:
            raise ValueError("response size limit")
        out["format"], out["entries"], out["status"] = inspect(body, source["kind"])
    except urllib.error.HTTPError as exc:
        out.update(http_status=exc.code, error="HTTP error")
    except Exception as exc:
        out["error"] = type(exc).__name__ + ": " + str(exc)[:200]
    out["elapsed_ms"] = round((time.monotonic() - start) * 1000)
    return out

def main():
    registry = json.loads((ROOT / "config/sources.yml").read_text(encoding="utf-8"))
    sources = registry["sources"]
    with cf.ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(check, sources))
    summary = {status: sum(r["status"] == status for r in results) for status in sorted({r["status"] for r in results})}
    report = {"checked_at": dt.datetime.now(dt.timezone.utc).isoformat(), "registry_version": registry["version"], "source_count": len(sources), "summary": summary, "results": results, "note": "Counts are source entries, not unique or playable channels. No publication approval implied."}
    target = ROOT / "reports/source_validation.json"
    target.parent.mkdir(exist_ok=True)
    target.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(summary))

if __name__ == "__main__":
    main()
