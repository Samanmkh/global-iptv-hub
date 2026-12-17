"""Viewing preference only. Live TV is independent of VOD filters."""
import re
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
