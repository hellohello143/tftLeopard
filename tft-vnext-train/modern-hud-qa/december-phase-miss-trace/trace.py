"""Offline recorded stage pipeline trace; no recognition re-execution."""
from pathlib import Path
import hashlib,json,collections
D=Path(__file__).resolve().parent
ROOT=D.parents[2]
PRIOR=D.parent/'december-phase-hud-diagnostic'
PINS={
 'PRIVATE-frozen-manual-review.json':'facca997fa84d02be2f008bfba3d05b23fc260ed3737da90f4fb2957fa6f09c9',
 'PRIVATE-predictions.json':'0323ae4642ef646ced967423efadb246a85c1c8b046c508a91cb5da9a04a4e55'}
CODE={
 'native_direct_predictor.py':'f6c6d22592010bbc9835b5f40a9f7ab54ad6cb3ebcc9951b8dbb1dfd50bcf8f0',
 'native720_exact_speed.py':'9b4c708bf49593e17ca3abad2c24fa3d2efdebbb9ff124dfeecbc3b60e53f20d',
 'native720_stage_track_fallback.py':'09779cf1f2018b0ec8c2fd01988f7bfd5c4d941344ead069f1b2501a185ee71c'}
def pinned(p,h):
    b=p.read_bytes()
    if hashlib.sha256(b).hexdigest()!=h:raise ValueError('input mismatch')
    return b
def selector(attempts):
    # Same existing native_direct_predictor.select decision on recorded evidence.
    good=[x for x in attempts if x['eligible'] and x['readback'].get('value') is not None]
    vals={x['readback']['value'] for x in good}
    return max(good,key=lambda x:x['geometry_score'])['readback']['value'] if good and len(vals)==1 else None
def complete_in_field(b,r):
    return r[0]<=b[0]<b[2]<=r[2] and r[1]<=b[1]<b[3]<=r[3]
def frac_in_field(b,r):
    i=max(0,min(b[2],r[2])-max(b[0],r[0]))*max(0,min(b[3],r[3])-max(b[1],r[1]))
    return i/max(1,(r[2]-r[0])*(r[3]-r[1]))
def verdict(x,t):
    return 'abstain' if x is None else 'exact' if type(x)==type(t) and x==t else 'wrong'
def run():
    for n,h in CODE.items():pinned(ROOT/'tft-public-footage/native-direct'/n,h)
    docs={n:json.loads(pinned(PRIOR/n,h)) for n,h in PINS.items()}
    truth=docs['PRIVATE-frozen-manual-review.json']['frames'];z=docs['PRIVATE-predictions.json']
    if z['freeze_sha256']!=PINS['PRIVATE-frozen-manual-review.json']:raise ValueError('truth binding mismatch')
    pred=z['results'];assert len(truth)==4 and set(pred)=={r['sha256'] for r in truth}
    counts=collections.defaultdict(collections.Counter);pairs=collections.Counter();misses=[]
    for row in truth:
        y=pred[row['sha256']]['result'];r=y['source_route']
        if not (r['eligible'] and r['exact_1280_pixels'] and r['source_viewport_xyxy']==r['normalized_viewport_xyxy']==[0,0,1280,720]):raise ValueError('unexpected viewport')
        t=row['fields']['phase.round_raw'];a=y['fields']['phase.round_raw'];attempts=[x['normalized_evidence'] for x in a['attempts']]
        # Route was exact 1280 pixel identity, all recorded boxes must match.
        if not all(x['source_roi_xyxy']==x['normalized_evidence']['roi'] for x in a['attempts']):raise ValueError('source transform mismatch')
        base=[x for x in attempts if x.get('source')=='generated_component_or_reviewed_geometry_hypothesis']
        conf=[x for x in attempts if x.get('source')=='independent_complete_stage_ocr']
        track=[x for x in attempts if 'track_roi'in x and x['readback'].get('method')=='strict_complete_stage_track_context']
        if len(attempts)!=len(base)+len(conf)+len(track):raise ValueError('unclassified trace')
        pre=selector(base)
        if conf:
            if len(conf)!=1:raise ValueError('unexpected independent guard count')
            with_guard=conf[0]['readback']['value']
        else:with_guard=pre
        restored=with_guard if with_guard is not None else selector(track)
        if restored!=a['value']:raise ValueError('trace reconstruction failed')
        outcomes={'pre_independent_guard':pre,'guard_no_track':with_guard,'default_guard_and_track':restored}
        for k,v in outcomes.items():
            counts[k].update([verdict(v,t['value'])])
            # Stage-only changes occur downstream of unchanged recorded economy/level
            # inference; these eight hidden outcomes do not demonstrate safety on
            # hidden STAGE (no hidden stage cases in this cohort).
            for f in ['lobby.level','economy.gold']:
                if row['fields'][f]['status']!='hidden':raise ValueError('unexpected economy reference')
                counts[k].update(['hidden_economy_level_withheld' if y['fields'][f]['value'] is None else 'hidden_economy_level_candidate'])
        pairs[verdict(restored,t['value'])+' -> '+verdict(pre,t['value'])]+=1
        if restored is None:
            misses.append({'phase_context':row['phase_context'],'exact_publication_date_claim':row['published_date_claim'] is not None,
                'normal_proposal_count':len(base),'normal_fully_inside_approx_manual_field':sum(complete_in_field(x['roi'],t['roi_xyxy']) for x in base),
                'normal_candidate_semantically_correct':pre==t['value'],
                'independent_confirmation_attempted':bool(conf),
                'independent_confirmation_view_count':sum(len(x['readback']['independent_views']) for x in conf),
                'independent_accepted_readings':sum(v is not None for x in conf for v in x['readback']['independent_views']),
                'expanded_track_candidates_with_location_and_rail_support':sum(bool(x['rail_context']['eligible'] and x['location_evidence']['eligible']) for x in track),
                'track_field_coverage_max_approx':round(max((frac_in_field(x['roi'],t['roi_xyxy']) for x in track),default=0),3) if track else None,
                'track_valid_raw_correct_below_reliability_gate':sum(x['readback']['pp'].get('raw_value')==t['value'] and x['readback']['pp'].get('value') is None for x in track),
                'track_invalid_full_token':sum(x['readback']['pp'].get('raw_value') is None for x in track),
                'recorded_default_abstention_reason':a['reason']})
    if len(misses)!=2:raise ValueError('expected two missed stages')
    return {'scope':'Trace-only diagnostic on previously disclosed four December-context static preview frames; no source-native or independent live qualification, no new inference/tuning/default changes.',
        'identity_route_frames':4,'stage_misses':misses,'paired_counts':counts,'default_to_pre_guard_transition':pairs,
        'comparison':'Pre-independent-confirmation exact base selector reconstructed from recorded first-stage proposals only; default value reconstructed from same trace, then compared. No model variants rerun. Guard/track downstream of identical hidden economy/level decision. No hidden-STAGE observations.',
        'no_actual_variant_inference':True}
if __name__=='__main__':print(json.dumps(run(),indent=2))
