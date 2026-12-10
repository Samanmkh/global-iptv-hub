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
