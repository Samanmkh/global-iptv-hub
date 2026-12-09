"""Generate reviewable EPG mappings from exact IDs or corroborated source IDs."""
from collections import defaultdict
from identity import normalize

def propose(guide_names, fresh_ids, inventory, source_links):
    by_id=defaultdict(set)
    by_name=defaultdict(set)
    for r in inventory:
        if not r.get("channel_id"):
            continue
        key=(r["channel_id"],r.get("feed_id") or "")
        by_id[key[0]].add(key)
        if normalize(r.get("name")):
            by_name[normalize(r["name"])].add(key)
    out=[]
    for epg_id,names in sorted(guide_names.items()):
        exact=by_id.get(epg_id,set())
        linked=source_links.get(epg_id,set())
        names_match=set()
        for name in names:
            names_match.update(by_name.get(normalize(name),set()))
        if len(exact)==1 and (not linked or linked==exact):
            keys,method=exact,"exact_id"
        elif not exact and len(linked)==1 and linked==names_match:
            keys,method=linked,"source_id_and_exact_name"
        else:
            keys,method=set(),"ambiguous_or_unmatched"
        if keys:
            cid,feed=next(iter(keys))
            out.append(dict(epg_id=epg_id,channel_id=cid,feed_id=feed,method=method,fresh=epg_id in fresh_ids,approved=False))
    return out
