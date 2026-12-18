"""Extract explicit episode hints, never infer missing season or episode."""
import re
PATTERN=re.compile(r"(?i)(?<![a-z0-9])(?:s(\d{1,2})[ ._-]*e(\d{1,3})|(\d{1,2})x(\d{1,3})|season[ ._-]+(\d{1,2})[ ._-]+episode[ ._-]+(\d{1,3}))(?![a-z0-9])")
def episode_hint(*values):
    matches=set()
    for value in values:
        if not isinstance(value,str):
            continue
        for m in PATTERN.finditer(value):
            nums=[int(n) for n in m.groups() if n is not None]
            if min(nums)>0:
                matches.add(tuple(nums))
    if len(matches)!=1:
        return None
    s,e=next(iter(matches))
    return {"season":s,"episode":e}


# Extract the show prefix and optional season from a single explicit label.
# File identity must be checked before resolution or file size breaks a tie.
from urllib.parse import unquote
import unicodedata

_LABEL=re.compile(r"(?<![a-z0-9])(?:(?:season|s)\s*(\d{1,2})\s*)?(?:episode|ep|e)\s*(\d{1,3})(?![a-z0-9])")


def label(value):
    words=" ".join(re.findall(r"[^\W_]+",unicodedata.normalize("NFKC",value).casefold()))
    # Accept the same explicit season/episode formats as episode_hint,
    # including 2x12. Reject contradictory explicit episode labels.
    explicit=PATTERN.search(words)
    if explicit:
        hint=episode_hint(words)
        if not hint:
            return None
        return words[:explicit.start()].strip(),hint["season"],hint["episode"]
    m=_LABEL.search(words)
    if not m:
        return None
    return words[:m.start()].strip(),int(m[1]) if m[1] else None,int(m[2])


def compatible_file(title,name,*,multiple=False):
    expected=label(title)
    actual=label(unquote(name.rsplit("/",1)[-1]))
    if not expected or not actual:
        return not multiple
    show,season,ep=expected
    other,s,n=actual
    if ep!=n or (season and s and season!=s):
        return False
    if show and other and show!=other:
        return False
    if multiple and (not show or not other or (season and not s)):
        return False
    return True
