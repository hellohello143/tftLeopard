"""V3.6 guarded fast round-token read. Offline, source-bound research.

Two lightweight sequence readers sometimes share the same glyph error.
When they agree, require corroboration from a different OCR model over
the whole token. Never replace a disagreement by a guessed or majority
value. Already strict two-view PP candidates are left unchanged.
"""
from __future__ import annotations
import time
import roi_panel_guarded_predictor as base
import native_direct_predictor as shared
FIELD='phase.round_raw'

def evidence_policy(v, values):
    """One independent exact positive, no contradictory available positives."""
    values=[x for x in values if x is not None]
    return v is not None and bool(values) and all(x==v for x in values)

def predict(image,diagnostic_all_fields=False):
    t=time.perf_counter_ns();out=base.predict(image,diagnostic_all_fields)
    if out.get('status')!='research_candidate_only':return out
    stage=out['fields'][FIELD];v=stage.get('value')
    if v is None:return out
    fast=[a for a in stage['attempts'] if a.get('eligible') and a['readback'].get('value')==v and a['readback'].get('method')=='two_sequence_agreement']
    if not fast:return out
    chosen=next((a for a in fast if a.get('roi')==stage['roi']),None)
    if chosen is None:raise RuntimeError('stage winner provenance missing')
    l,y,r,b=chosen['roi'];tight=[l,y,r,b]
    # Include neighboring support on both sides on fallback to avoid
    # agreeing only because the complete first or last digit is clipped.
    expansion=[max(0,l-2),max(0,y-1),min(image.width,r+3),min(image.height,b+2)]
    first=shared.pp_fast(image.crop(tight),FIELD,False)
    observed=[first['value']];calls=first['pp_inferences']
    if first['value'] is None:
        alt=shared.pp_fast(image.crop(expansion),FIELD,False);observed.append(alt['value']);calls+=alt['pp_inferences']
    ok=evidence_policy(v,observed)
    stage['attempts'].append({'roi':tight,'guard_roi':expansion,'eligible':True,'attempted':True,'geometry_score':chosen['geometry_score'],
        'source':'independent_complete_stage_ocr','readback':{'value':v if ok else None,'independent_views':observed,'pp_inferences':calls,'method':'strict_independent_full_token_match'}})
    if not ok:stage.update(value=None,roi=None,reason='fast_sequence_missing_independent_exact_support')
    else:stage['reason']='fast_sequence_independent_complete_stage_match'
    out['elapsed_ms']=(time.perf_counter_ns()-t)/1e6
    return out
