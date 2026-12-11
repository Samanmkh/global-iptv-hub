"""Release year policy: newest first, no guessed years."""
from datetime import datetime, timezone
import re

def release_year(value, current=None):
    current=current or datetime.now(timezone.utc).year
    if isinstance(value,int) and not isinstance(value,bool):
        year=value
    elif isinstance(value,str) and re.fullmatch(r"[0-9]{4}",value.strip()):
        year=int(value)
    else:
        return None
    return year if 2000<=year<=current else None
