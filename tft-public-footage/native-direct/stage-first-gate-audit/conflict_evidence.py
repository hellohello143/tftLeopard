"""Post-study stage conflict attribution; no source IDs or raw labels."""
from evaluate import *
import raw_padded as p
new.configure();refs=truth();c=collections.Counter()
for g,rows in datasets().items():
    for i,(im,r) in enumerate(rows):
        gt=refs[g,i][F]
        if gt[0]!='agreed_readable':continue
        for mode in (False,True):
            z=down(im,mode);old=new.predict(z)
            if old['fields'][F]['value'] is not None:continue
            o,au=p.predict(z)
            if not au['corroborated']:continue
            ev=old['fields'][F]['attempts'];c['old_miss_local_raw_corroborated']+=1
            c['other_old_PP_pair_conflict']+=int(any(x['pair'] is not None and x['pair']!=gt[1] for a in ev for x in a['readback'].get('pp_views',[])))
            c['other_old_fast_conflict']+=int(any(x is not None and x!=gt[1] for a in ev for x in a['readback'].get('fast_views',[])))
            c['other_old_base_view_conflict']+=int(any(x.get('value') is not None and x['value']!=gt[1] for a in ev for x in a['readback'].get('views',[])))
            c['new_raw_guard_conflict']+=int(any(a['readback']['raw_guard_pp']['pair'] is not None and a['readback']['raw_guard_pp']['pair']!=gt[1] for a in o['fields'][F]['attempts'] if a.get('source')==p.REASON))
print(json.dumps({'scope':'Post-disclosure diagnostic evidence, aggregated old misses only. No individual predictions or coordinates.','counts':dict(c)},indent=2))
