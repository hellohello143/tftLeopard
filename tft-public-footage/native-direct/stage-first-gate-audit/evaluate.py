import collections,sys,json
from pathlib import Path
P=Path(__file__).resolve().parent;sys.path.insert(0,str(P.parent))
from eval_lowres_stage_track_dev import datasets,truth,status,down,new
F=new.F
def reason(z,expected):
    o=z['fields'][F]
    if o['value']==expected:return 'correct'
    if o['value'] is not None:return 'wrong'
    attempts=o['attempts'];fb=[a for a in attempts if a.get('source') in ('track_localized_original_stage_pair','fixed_layout_complete_pair_with_rail_or_independent_fast_guard') or 'rail_context' in a]
    vals={a['readback']['value'] for a in attempts if a['readback'].get('value') is not None}
    if len(vals)>1:return 'conflicting_accepted_readbacks'
    if not attempts:return 'no_stage_geometry_attempt'
    if not fb:return 'base_geometry_only_no_fallback'
    if vals:return 'acceptance_prior_conflict_or_other'
    pp=[p for a in fb for p in a['readback'].get('pp_views',[])]
    if not pp:return 'no_fallback_pp_views'
    strong={p['pair'] for p in pp if p['pair'] is not None and p['score']>=.85}
    if expected not in strong:return 'reference_pair_not_strong_any_fallback_pp'
    return 'reference_pair_present_but_guard_withheld'
def main():
    new.configure();refs=truth();counts=collections.defaultdict(collections.Counter);gates=collections.defaultdict(collections.Counter);oracles=collections.defaultdict(collections.Counter)
    for group,rows in datasets().items():
        for i,(im,r) in enumerate(rows):
            gt=refs[group,i][F]
            for jpeg in (False,True):
                src=down(im,jpeg);arm=group+'/'+('jpeg73' if jpeg else 'plain');base=new.base.predict(src);out=new.predict(src)
                for k,z in [('base',base),('track',out)]:counts[arm][k+'_'+status(z['fields'][F]['value'],gt)]+=1
                for f in new.base.FIELDS[1:]:assert base['fields'][f]==out['fields'][f]
                if gt[0]!='agreed_readable':continue
                b=new.v2.original_box(r['rater1_tight_roi_xyxy']);guard=new.v2.enlarged(b,1,1)
                # Read oracle crops separately with unchanged source reader.
                q=new.read(src,b);r2=new.read(src,guard);g=gates[arm];c=oracles[arm]
                c['tight_'+status(q['value'],gt)]+=1;c['padded_'+status(r2['value'],gt)]+=1
                g[reason(out,gt[1])]+=1
                if out['fields'][F]['value'] is None:
                    c['withheld_fields']+=1;c['withheld_tight_'+status(q['value'],gt)]+=1;c['withheld_padded_'+status(r2['value'],gt)]+=1
                    c['withheld_tight_complete_support']+=int(new.complete_support(src,b))
                    c['withheld_padded_complete_support']+=int(new.complete_support(src,guard))
                    c['withheld_tight_dash']+=int(new.dash_evidence(src.crop(b)))
                    c['withheld_padded_dash']+=int(new.dash_evidence(src.crop(guard)))
                    c['withheld_tight_top_source_boundary']+=int(b[1]==0)
                    c['withheld_known_crop_linked_rail']+=int(new.linked_rail(src,guard,new.tracks(src)) is not None)
                    c['withheld_actual_attempt_geometry_covers_oracle']+=int(any(a.get('roi') and a['roi'][0]<=b[0] and a['roi'][1]<=b[1] and a['roi'][2]>=b[2] and a['roi'][3]>=b[3] for a in out['fields'][F]['attempts']))
                    vv=q['pp_views']+r2['pp_views'];c['withheld_oracle_strong_reference_pp']+=int(any(a['pair']==gt[1] and a['score']>=.85 for a in vv))
                    c['withheld_oracle_strong_conflicting_pp']+=int(any(a['pair'] is not None and a['pair']!=gt[1] and a['score']>=.85 for a in vv))
    print(json.dumps({'scope':'Previously designated development/staged reference crops with two correlated source640 transforms; human ROI is diagnostic oracle only, not operational stage prediction. No new footage, source fitting, forward cohort or model promotion.','counts':dict(counts),'first_gates':dict(gates),'crop_oracle':dict(oracles)},indent=2))
if __name__=='__main__':main()
