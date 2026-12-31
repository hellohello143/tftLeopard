"""Trace-only paired preview crop audit, exact frozen hashes, no inference."""
import collections,hashlib,json,statistics
from pathlib import Path
from PIL import Image
D=Path(__file__).resolve().parent
ROOT=D.parents[2]
P=D.parent/'private'
RAW=D.parents[1]/'modern-global-acquisition/private'
PINS={
 'highres-live-split-freeze.json':'df327943992662f13c79c6c05205177801025525c891ecad47bf55aa55cfb136',
 'highres-live-independent-truth-freeze.json':'bc9fa4b08fb53bdc612ac49ddc59eaf30e51e2ef049c4cdb62c920132c03c901',
 'highres-live-heldout-predictions.json':'84fd901babaf6caf454feca6435ba6edc2c85830af42d4499c798e45404614c9',
 'independent-truth-freeze.json':'f38f35e40178287cb587b1e137303a8ef6ee3a03b1bbfe53cbad63d0ece04249',
 'wave2-truth-freeze.json':'2fe0feb75db2181aa564f93e16dc01b8614a3044c466a681bf34966b866a8807'}
MODEL='bbfce09aa2d3e7a0a9345ec68fbf5ab98b22ac5b131df227682bc4371e8e4737'
def sha(b):return hashlib.sha256(b).hexdigest()
def load():
    d={}
    for n,h in PINS.items():
        b=(P/n).read_bytes()
        if sha(b)!=h:raise ValueError('input pin mismatch')
        d[n]=json.loads(b)
    if sha((ROOT/'tft-public-footage/native-highres/predictor.py').read_bytes())!=MODEL:raise ValueError('old predictor source pin mismatch')
    return d
def image(r):
    if Path(r['local_name']).name!=r['local_name']:raise ValueError('source name not local basename')
    a=[p for p in RAW.rglob(r['local_name']) if p.is_file() and not p.is_symlink() and p.resolve().is_relative_to(RAW.resolve()) and sha(p.read_bytes())==r['source_sha256']]
    if len(a)!=1:raise ValueError('not exact unique source')
    with Image.open(a[0]) as z:return z.convert('RGB')
def verify_crop(im,r,kind):
    b=r[kind+'_roi_xyxy'];h=r[kind+'_roi_rgb_raw_sha256']
    if b is None:
        if h is not None:raise ValueError('crop digest without box')
        return
    if len(b)!=4 or not all(type(v) is int for v in b) or not(0<=b[0]<b[2]<=im.width and 0<=b[1]<b[3]<=im.height):raise ValueError('invalid ROI')
    if sha(im.crop(tuple(b)).tobytes())!=h:raise ValueError('crop RGB digest mismatch')
def coverage(b,t):
    if b is None:return 0.
    return max(0,min(b[2],t[2])-max(b[0],t[0]))*max(0,min(b[3],t[3])-max(b[1],t[1]))/((t[2]-t[0])*(t[3]-t[1]))
def same(a,b):return a is not None and type(a) is type(b) and a==b
def verdict(a,t):
    return 'abstain' if a is None else 'exact' if same(a,t) else 'wrong'
def run():
    d=load();split=d['highres-live-split-freeze.json']['rows'];s={r['source_sha256']:r for r in split if r['partition']=='heldout' and isinstance(r['published_date'],str) and r['published_date'].startswith('2026-12')}
    if len(s)!=6:raise ValueError('unexpected paired date-claim cohort')
    truth=d['highres-live-independent-truth-freeze.json'];pred=d['highres-live-heldout-predictions.json']
    if truth['split_sha256']!=PINS['highres-live-split-freeze.json'] or pred['source_split_sha256']!=PINS['highres-live-split-freeze.json'] or pred['predictor_sha256']!=MODEL:raise ValueError('run binding mismatch')
    h=[x for x in truth['rows'] if x['source_sha256'] in s]
    low={ (x['source_sha256'],x['field']):x for n in ('independent-truth-freeze.json','wave2-truth-freeze.json') for x in d[n]['rows']}
    primary=pred['runs']['operational']['predictions'];diagnostic=pred['runs']['diagnostic_all_fields']['predictions']
    seen={};counts=collections.Counter();causes=collections.Counter();ratio=[];support=[]
    for ref in h:
        hsh=ref['source_sha256'];field=ref['field'];lo=low[(s[hsh]['source_lowres_sha256'],field)]
        for mode,row in [('high',ref),('low',lo)]:
            id=row['source_sha256']
            im=seen.setdefault(id,image(row)) if id not in seen else seen[id]
            if im.size!=((1280,720) if mode=='high' else (480,360)):raise ValueError('unexpected source raster')
            counts[mode+'_source_row_hash_verified']+=1
            for kind in ('outer','tight'):
                verify_crop(im,row,kind)
                counts[mode+'_'+kind+'_verified']+=int(row[kind+'_roi_xyxy'] is not None)
        p=primary[hsh]
        if p['viewport']!=[0,0,1280,720]:raise ValueError('not original 1280 coordinate system')
        x=p['fields'][field];dx=diagnostic[hsh]['fields'][field]
        if ref['manual_visibility']!=lo['manual_visibility']:counts['paired_visibility_disagreement']+=1
        else:counts['paired_visibility_agreement']+=1
        if ref['manual_visibility']!='visible':
            counts['hidden_primary_'+('withheld' if x['value'] is None else 'candidate')]+=1;continue
        a=ref['manual_ground_truth'];counts['visible_stage_value_pair_agreement']+=int(same(a,lo['manual_ground_truth']))
        if field!='phase.round_raw':raise ValueError('unexpected visible field')
        b=ref['tight_roi_xyxy'];c=lo['tight_roi_xyxy'];ratio.append(((b[2]-b[0])/(c[2]-c[0]),(b[3]-b[1])/(c[3]-c[1])))
        counts['older_operational_'+verdict(x['value'],a)]+=1
        if x['value'] is not None:continue
        aa=x['attempts'];rr=[q for q in aa if q['attempted']];da=dx['attempts']
        tight=max((coverage(q['roi'],b) for q in aa),default=0)
        outer=max((coverage(q['roi'],ref['outer_roi_xyxy']) for q in aa),default=0)
        eligible=max((coverage(q['roi'],b) for q in aa if q['eligible']),default=0)
        attempted=max((coverage(q['roi'],b) for q in rr),default=0)
        causes['misses']+=1;causes['with_any_full_tight_proposal']+=int(tight==1.)
        causes['with_any_eligible_full_tight_proposal']+=int(eligible==1.)
        causes['with_any_attempted_full_tight_proposal']+=int(attempted==1.)
        causes['no_operational_ocr_attempt']+=int(not rr)
        causes['recorded_anchor_withheld']+=int(p['stage_anchor']['reason']=='withheld_anchor_ambiguity_or_low_score')
        causes['operational_attempt_readback_exact']+=int(any(same(q['readback'].get('value'),a) for q in rr))
        causes['existing_allfields_diagnostic_attempt_readback_exact']+=int(any(same(q['readback'].get('value'),a) for q in da if q['attempted']))
        causes['existing_allfields_diagnostic_final_exact']+=int(same(dx['value'],a))
        support.append({'tight_reference_coverage_max':round(tight,3),'outer_reference_coverage_max':round(outer,3),'eligible_tight_coverage_max':round(eligible,3),'attempted_tight_coverage_max':round(attempted,3)})
    if len(seen)!=12 or counts['paired_visibility_agreement']!=18 or causes['misses']!=4:raise ValueError('cohort/trace mismatch')
    return {'scope':'Six December publication-date-claimed paired edited publisher previews (six underlying frames, not 12 independent), frozen old route trace only. Unknown native capture/date/patch, one source patch claim. Old initial highres predictor, not current guarded default. No new inference, labels, score or tuning.','source_rasters':{'high_delivered':[1280,720],'low_delivered':[480,360],'actual_native_unknown':True,'deterministic_downsample_not_established':True},'unique_source_hashes_verified':len(seen),'counts':counts,'stage_tight_box_high_to_low_pixel_ratios_median':{'width':round(statistics.median(x[0] for x in ratio),3),'height':round(statistics.median(x[1] for x in ratio),3)},'miss_support':causes,'unlinked_approximate_roi_support':sorted(support,key=lambda z:tuple(z.values())),'roi_support_not_glyph_completeness':True,'model_changed':False}
if __name__=='__main__':print(json.dumps(run(),indent=2,allow_nan=False))
