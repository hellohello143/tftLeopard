import collections,json,hashlib,sys,os
from pathlib import Path
from PIL import ImageEnhance,Image
P=Path(__file__).resolve().parent;sys.path.insert(0,str(P.parent))
from eval_lowres_gold_adaptive_dev import datasets,D,truth,down,status
import lowres_gold_adaptive_candidate as a
import lowres_source_predictor as v2
F=a.F
def out_status(o,gt):
    return status(o['fields'][F]['value'],gt)
def attr(o,gt,candidate_count=None):
    if o['fields'][F]['value']==gt[1]:return 'correct'
    if o['fields'][F]['value'] is not None:return 'wrong'
    if not o.get('panel_eligible'):return 'shop_gate'
    aa=o['fields'][F]['attempts']
    if candidate_count is not None and candidate_count>1:return 'multiple_adaptive_candidates'
    if not aa:return 'no_admitted_coin_token_geometry'
    vals={x['readback']['value'] for x in aa if x['readback'].get('value') is not None}
    if len(vals)>1:return 'conflicting_numeric_values'
    if not vals:
        allviews=[p for x in aa for p in x['readback'].get('views',[])]
        if any(x.get('value')==gt[1] for x in allviews):return 'one_view_correct_other_unverified'
        return 'complete_token_readback_failed_or_disagreed'
    return 'final_guard_or_other'
def main():
    a.configure();refs=truth();s=collections.defaultdict(collections.Counter);fail=collections.defaultdict(collections.Counter);rois={}
    for g,f in [('live_dev','highres-live-consensus-reference.json'),('staged','official-consensus-reference.json')]:
        for q in json.loads((D/f).read_text())['rows']:
            if q['field']==F:rois[g,q['source_sha256']]=q.get('rater1_tight_roi_xyxy')
    for g,rows in datasets().items():
        for i,(im,r) in enumerate(rows):
            gt=refs[g,i][F]
            variants={'plain':down(im),'jpeg73':down(im,True),'dim70':ImageEnhance.Brightness(down(im,True)).enhance(.7)}
            for k,img in variants.items():
                baseline=a.base.predict(img);adapt=a.predict(img)
                c=s[g+'/'+k];c['baseline_'+out_status(baseline,gt)]+=1;c['adaptive_'+out_status(adapt,gt)]+=1
                for f in a.base.base.FIELDS[:2]:assert baseline['fields'][f]==adapt['fields'][f]
                if gt[0]!='agreed_readable':continue
                b=v2.original_box(rois[g,r['source_sha256']]);guard=v2.enlarged(b,1,1)
                oracle=v2.local_views(img,b,F,guard)
                c['oracle_'+status(oracle['value'],gt)]+=1
                qs=a.adaptive_coin_pairs(img,{'panel_origin_xy':baseline['panel_geometry_source_origin_xy']}) if baseline.get('panel_eligible') and baseline['fields'][F]['value'] is None else []
                for name,z,n in [('baseline',baseline,None),('adaptive',adapt,len(qs))]:
                    reason=attr(z,gt,n);fcount=fail[g+'/'+k+'/'+name];fcount[reason]+=1
                    if z['fields'][F]['value'] is None:
                        fcount['oracle_when_withheld_'+status(oracle['value'],gt)]+=1
                        fcount['adaptive_geometry_pair_count_'+str(len(qs))]+=1
    print(json.dumps({'scope':'Same previously designated live-development and staged references plus three correlated 640 transforms. Gold numeric oracle uses independently reviewed old source tight ROI only; not a coin/scene-admitted prediction. No new or heldout sources, threshold change, training or model promotion.','counts':dict(s),'readable_first_failure':dict(fail)},indent=2))
if __name__=='__main__':main()
