"""Viewing preference only. Live TV is independent of VOD filters."""
import re
import json
from pathlib import Path
from urllib.parse import unquote

DOC = re.compile(
    r"\b(?:documentar(?:y|ies|io|ios|ia|ias|film|films)|documentaires?|dokumentarfilm[e]?|"
    r"dokumentation(?:en)?|belgesel(?:ler)?|مستند(?:های?|ات)?|وثائقي|docu[ -]?(?:series|drama|film|serial))\b",
    re.IGNORECASE,
)


def documentary(*rows):
    for row in rows:
        if not row:
            continue
        if row.get("is_documentary") is True:
            return True
        for field in ("title", "series_title", "kind", "archive_id", "identifier", "id",
                      "subject", "collection", "genre", "genres", "category", "categories",
                      "discovered_categories", "description", "name", "url"):
            value=row.get(field)
            if value and DOC.search(unquote(str(value)).replace("_"," ")):
                return True
    return False


ANIMATION = re.compile(
    r"\b(?:animation(?:andcartoons)?|animated|anime|cartoons?|animacion|animación|animasyon|dessins? animés?|انیمیشن|انیمه|کارتون|hilda|heat[ -]+guy[ -]+j)\b",
    re.IGNORECASE,
)

def animation(*rows):
    for row in rows:
        if not row:
            continue
        if row.get("is_animation") is True:
            return True
        for field in ("title", "series_title", "series_id", "kind", "archive_id", "identifier",
                      "subject", "collection", "genre", "genres", "category", "categories",
                      "discovered_categories", "name", "url"):
            value = row.get(field)
            if value and ANIMATION.search(unquote(str(value)).replace("_", " ").replace("-", " ")):
                return True
    return False

def excluded_vod(*rows):
    return documentary(*rows) or animation(*rows)

AIR_DATES=json.loads((Path(__file__).resolve().parents[1]/"config/episode_airdates.json").read_text())


def airdate_record(row):
    """A guide identifies the episode. It never grants publication approval."""
    entry=AIR_DATES.get(row.get("id"))
    if entry and all(entry[k]==row.get(k) for k in ("archive_id","title")):
        return entry
    return None


def effective_year(row):
    entry=airdate_record(row)
    return int(entry["airdate"][:4]) if entry else row.get("year")


def discussion(row):
    return bool(re.search(r"\b(?:talk show|podcast|video podcast|hosts? discuss|\b\w+ (?:and|&amp;|&) \w+ talk about)\b",
                          str(row.get("description",""))+" "+str(row.get("title","")),re.I))

def non_fiction_program(row):
    text=" ".join(str(row.get(k) or "") for k in ("title","archive_id","id","description")).replace("_"," ")
    if re.search(r"(?i)\b(?:news report|news bulletin|DVD disc|video game megamix|going buoy!|season \d+ (?:to \d+|VCD))(?=\W|$)",str(row.get("title",""))):
        return True
    return discussion(row) or bool(re.search(
        r"\b(?:gameplay|let['’]s play|madden(?: nfl)?|all.pro football 2k8|apf 2k8|sports simulation|full game replay)\b",
        text,re.I))
