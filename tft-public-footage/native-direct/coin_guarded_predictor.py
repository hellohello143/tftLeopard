"""Experimental guarded gold: every value requires coin+complete token, never merely a number elsewhere on the panel."""
from __future__ import annotations
import time
import native_direct_predictor as shared
import direct_fast_predictor as fast
from coin_anchor_predictor import coin_token_pairs

def predict(image, diagnostic_all_fields=False):
    st=time.perf_counter_ns();out=fast.predict(image,diagnostic_all_fields)
    if out['status']!='research_candidate_only' or not out['panel_eligible']:return out
    f='economy.gold';z=out['fields'][f];old=z['value']
    z.update(value=None,roi=None,reason='coin_anchor_required_for_every_gold_value')
    pairs=coin_token_pairs(image,out['panel_geometry_evidence'])
    if len(pairs)==1:
        q=pairs[0];a=shared.pp_fast(image.crop(q['roi']),f,False);g=shared.pp_fast(image.crop(q['guard_roi']),f,False)
        val=a['value'] if a['value'] is not None and a['value']==g['value'] else None
        if old is not None and old!=val:val=None
        z['attempts'].append(dict(**q,eligible=True,attempted=True,geometry_score=0.,readback={'value':val,'pp_inferences':2},method='mandatory_coin_spatial_consensus'))
        if val is not None:z.update(value=val,roi=q['roi'],reason='coin_confirmed_complete_spatial_consensus')
    out['elapsed_ms']=(time.perf_counter_ns()-st)/1e6
    return out
