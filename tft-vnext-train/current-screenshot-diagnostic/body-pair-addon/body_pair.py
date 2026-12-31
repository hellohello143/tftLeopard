"""Body-only paired add-on: reuse exact current screenshot sample receipt, private scope."""
import argparse,hashlib,importlib.util,json,math,statistics,subprocess,sys,time
from pathlib import Path
from collections import Counter
from PIL import Image
import numpy as np
H=Path(__file__).resolve().parent;DIAG=H.parent;ENTITY=DIAG.parent/'entity-localization'
sys.path.insert(0,str(DIAG))
import diagnostic as d
from diagnostic import need,read,write,sha,sha_file,valid_box,digest_ok
sys.path.insert(0,str(ENTITY/'ridge-support-islands'))
from islands import locate_alt
sys.path.insert(0,str(ENTITY/'thumbnail-ridges-fast'))
from fast_ridges import locate
spec=importlib.util.spec_from_file_location('existing_body_matching',ENTITY/'ridge-stage-loss-audit'/'audit.py');matcher=importlib.util.module_from_spec(spec);spec.loader.exec_module(matcher)
SCOPE='current_visual_body_review_extension_v1';ZONES=('board','bench');ARMS=('baseline','support_islands');CAPS=(8,16,40)
def pins():
    for line in (H/'DEPENDENCIES.lock').read_text().splitlines():
        h,path=line.split(maxsplit=1);need(sha_file(H/path)==h,'existing dependency/frozen candidate changed')
def template(directory,sample_sha,out):
    pins();s,_=d.load_samples(directory,sample_sha)
    q=dict(schema=SCOPE,sample_sha256=sample_sha,reviewer='REPLACE',frames=[dict(occurrence_id=r['occurrence_id'],scene_status='unreviewed',zones={k:dict(coverage='unreviewed',reviewed_roi_xyxy=None,verified_empty=False,refs=[],reason='REPLACE') for k in ZONES}) for r in s['frames']])
    write(out,q);return dict(template_sha256=sha_file(out))
def contains(a,b):return a[0]<=b[0]<b[2]<=a[2] and a[1]<=b[1]<b[3]<=a[3]
def validate_labels(s,ims,g,sample_sha,freeze_mode):
    need(g.get('schema')==SCOPE and g.get('sample_sha256')==sample_sha and isinstance(g.get('reviewer'),str) and g['reviewer'].strip() not in ('','REPLACE'),'body reviewer/sample binding')
    need(len(g['frames'])==len(s['frames']),'wrong body occurrence count');seen={}
    for row,label,im in zip(s['frames'],g['frames'],ims):
        need(row['occurrence_id']==label['occurrence_id'] and label['scene_status'] in ('board_verified','not_board','unknown') and set(label['zones'])==set(ZONES),'body occurrence/scene invalid')
        boxes=set()
        for zone,q in label['zones'].items():
            cover=q.get('coverage');roi=q.get('reviewed_roi_xyxy');refs=q.get('refs')
            need(cover in ('exhaustive_visible','partial','unobserved') and isinstance(refs,list) and type(q.get('verified_empty')) is bool and isinstance(q.get('reason'),str) and q['reason'] not in ('','REPLACE'),'invalid explicit zone review')
            if cover=='unobserved':
                need(roi is None and not refs and not q['verified_empty'],'unobserved region cannot be empty/labeled');h=None
            else:
                need(label['scene_status']=='board_verified' and valid_box(roi,im.width,im.height),'reviewed zone requires board scene and ROI')
                h=sha(im.crop(roi).tobytes())
                if cover=='exhaustive_visible':
                    need(q['verified_empty']==(len(refs)==0),'complete empty requires explicit assertion')
                    need(all(z.get('status')=='visible' and z.get('kind')=='body' for z in refs),'partial/marker-only refs require partial review')
                else:need(not q['verified_empty'],'partial region cannot assert empty')
            if freeze_mode:q['roi_rgb_sha256']=h
            else:need(q.get('roi_rgb_sha256')==h,'zone hash changed')
            for x in refs:
                b=x.get('roi_xyxy');need(valid_box(b,im.width,im.height) and roi is not None and contains(roi,b),'body ref outside reviewed zone')
                need(x.get('kind') in ('body','marker_only') and x.get('status') in ('visible','partial') and (x['kind']!='marker_only' or x['status']=='partial'),'bad body ref type')
                need(x.get('identity') is None and x.get('ownership') is None and tuple(b) not in boxes,'identity/duplicate body reference prohibited')
                boxes.add(tuple(b));h=sha(im.crop(b).tobytes())
                if freeze_mode:x['crop_rgb_sha256']=h
                else:need(x.get('crop_rgb_sha256')==h,'reference crop changed')
        signature=json.dumps([label['scene_status'],label['zones']],sort_keys=True,separators=(',',':'))
        same=row['analysis_rgb_sha256'];need(same not in seen or signature==seen[same],'identical pixels with inconsistent body review');seen[same]=signature
def freeze(directory,sample_sha,review,out):
    pins();s,ims=d.load_samples(directory,sample_sha);g=read(review);validate_labels(s,ims,g,sample_sha,True)
    g.update(frozen_before_predictions=True,frozen_utc=d.utc(),source_kind=s['source_kind'],route=s['route']);write(out,g);return dict(body_truth_sha256=sha_file(out))
def validated(directory,sample_sha,truth,truth_sha):
    pins();s,ims=d.load_samples(directory,sample_sha);g=read(truth,truth_sha)
    need(g.get('frozen_before_predictions') is True and g.get('frozen_utc') and g.get('source_kind')==s['source_kind'] and g.get('route')==s['route'],'unfrozen body review')
    validate_labels(s,ims,g,sample_sha,False);return s,ims,g
def geometry(im,scene,arm,cap):
    if scene!='board_verified':return [],'scene_abstain'
    w,h=im.size;fn=locate if arm=='baseline' else locate_alt
    if 480<=w<=800 and 270<=h<=450 and abs(w/h-16/9)<=.04:
        return [q['body_xyxy'] for q in fn(im,cap)],'direct_lowres_frozen'
    if w in (1280,1920,2560) and h*16==w*9:
        s=w//640;z=im.resize((640,360),Image.Resampling.BILINEAR)
        return [[x*s for x in q['body_xyxy']] for q in fn(z,cap)],'fixed_integer_viewport_normalized'
    return [],'unsupported_as_delivered'
def predictions(directory,sample_sha,gates,gates_sha,truth_sha,out):
    pins();s,ims=d.load_samples(directory,sample_sha);g=read(gates,gates_sha)
    need(g.get('sample_sha256')==sample_sha and g.get('truth_sha256')==truth_sha and len(g['rows'])==len(ims) and digest_ok(truth_sha),'scene gate freeze binding')
    rows=[]
    for i,(r,q,im) in enumerate(zip(s['frames'],g['rows'],ims)):
        need(r['occurrence_id']==q['occurrence_id'] and r['analysis_rgb_sha256']==q['analysis_rgb_sha256'] and q['scene_status'] in ('board_verified','not_board','unknown'),'scene gate mismatch')
        a={}
        for cap in CAPS:
            a[str(cap)]={}
            for arm in ARMS if i%2==0 else ARMS[::-1]:
                t=time.perf_counter_ns();boxes,route=geometry(im,q['scene_status'],arm,cap);ms=(time.perf_counter_ns()-t)/1e6
                a[str(cap)][arm]=dict(route=route,boxes=boxes,elapsed_ms=ms)
        rows.append(dict(occurrence_id=r['occurrence_id'],analysis_rgb_sha256=r['analysis_rgb_sha256'],arms=a))
    write(out,dict(schema='current_body_paired_predictions_v1',sample_sha256=sample_sha,truth_sha256=truth_sha,gates_sha256=gates_sha,rows=rows,candidate_only=True,identity=None,ownership=None,occupancy='unknown'))
def normalized(boxes,w,h):return [[v*(640/w if i%2==0 else 360/h) for i,v in enumerate(b)] for b in boxes]
def score(directory,sample_sha,truth,truth_sha,pred,gates_sha):
    s,ims,g=validated(directory,sample_sha,truth,truth_sha);p=read(pred)
    need(p.get('schema')=='current_body_paired_predictions_v1' and p.get('sample_sha256')==sample_sha and p.get('truth_sha256')==truth_sha and p.get('gates_sha256')==gates_sha and p.get('candidate_only') is True and p.get('occupancy')=='unknown' and p.get('identity') is None and p.get('ownership') is None,'body prediction binding')
    need(len(p['rows'])==len(ims),'prediction membership')
    out={k:{str(c):{a:dict(proposals=0,timing=[],routes=Counter(),subsets={}) for a in ARMS} for c in CAPS} for k in ('all_occurrences','unique_analysis_pixels_first_only')}
    seen=set();coverage={k:Counter() for k in ZONES}
    for r,t,z,im in zip(s['frames'],g['frames'],p['rows'],ims):
        need(r['occurrence_id']==t['occurrence_id']==z['occurrence_id'] and r['analysis_rgb_sha256']==z['analysis_rgb_sha256'] and set(z['arms'])=={str(c) for c in CAPS},'prediction occurrence mismatch')
        w,h=im.size;unique=r['analysis_rgb_sha256'] not in seen;seen.add(r['analysis_rgb_sha256'])
        for k,q in t['zones'].items():coverage[k][q['coverage']]+=1;coverage[k]['verified_empty']+=int(q['verified_empty'])
        visible={k:[q['roi_xyxy'] for q in t['zones'][k]['refs'] if q['kind']=='body' and q['status']=='visible'] for k in ZONES}
        partial=[q['roi_xyxy'] for k in ZONES for q in t['zones'][k]['refs'] if q['kind']=='body' and q['status']=='partial']
        sets={'visible_all':visible['board']+visible['bench'],'visible_board':visible['board'],'visible_bench':visible['bench'],'partial_body':partial,'visible_plus_partial':visible['board']+visible['bench']+partial}
        for cap in CAPS:
            need(set(z['arms'][str(cap)])==set(ARMS),'paired arm missing')
            for arm,a in z['arms'][str(cap)].items():
                boxes=a['boxes'];need(len(boxes)<=cap and all(valid_box(b,w,h) for b in boxes),'invalid candidate box/count')
                need(a['route'] in ('direct_lowres_frozen','fixed_integer_viewport_normalized','scene_abstain','unsupported_as_delivered') and (a['route'] not in ('scene_abstain','unsupported_as_delivered') or not boxes) and (t['scene_status']=='board_verified' or not boxes),'invalid abstention')
                need(type(a['elapsed_ms']) in (int,float) and math.isfinite(a['elapsed_ms']) and a['elapsed_ms']>=0,'invalid runtime')
                for family in ('all_occurrences','unique_analysis_pixels_first_only') if unique else ('all_occurrences',):
                    row=out[family][str(cap)][arm];row['proposals']+=len(boxes);row['timing'].append(a['elapsed_ms']);row['routes'][a['route']]+=1
                    for name,refs in sets.items():
                        q=row['subsets'].setdefault(name,dict(refs=0,iou_matches=0,center_matches=0));q['refs']+=len(refs);q['iou_matches']+=matcher.assess(boxes,refs,False)[0];q['center_matches']+=matcher.assess(normalized(boxes,w,h),normalized(refs,w,h),True)[0]
    for family in out.values():
        for c in family.values():
            for a in c.values():
                tt=a.pop('timing');a['predecoded_single_pass_ms']=dict(median=round(statistics.median(tt),3),maximum=round(max(tt),3),calls=len(tt));v=a['subsets']['visible_all'];v.update(iou_missed=v['refs']-v['iou_matches'],iou_unmatched_unknown=a['proposals']-v['iou_matches'])
    return dict(schema='current_body_paired_aggregate_v1',sample_sha256=sample_sha,truth_sha256=truth_sha,prediction_sha256=sha_file(pred),scene_gates_sha256=gates_sha,source_kind=s['source_kind'],source_route=s['route'],occurrences=len(ims),unique_analysis_pixels=len(seen),conservative_source_family_count=1,independent_source_claim=False,coverage_by_zone={k:dict(v) for k,v in coverage.items()},counts=out,qualification=False,training=False,precision_claim=False,identity_claim=False,occupancy_claim=False)
def diagnose(directory,sample_sha,truth,truth_sha,out):
    s,ims,g=validated(directory,sample_sha,truth,truth_sha);need(not out.exists(),'new private output folder')
    out.mkdir(mode=0o700);gates=out/'scene-gates.json';write(gates,dict(sample_sha256=sample_sha,truth_sha256=truth_sha,rows=[dict(occurrence_id=r['occurrence_id'],analysis_rgb_sha256=r['analysis_rgb_sha256'],scene_status=q['scene_status']) for r,q in zip(s['frames'],g['frames'])]))
    gs=sha_file(gates);p=out/'private-body-predictions.json';subprocess.run([sys.executable,'-B',str(Path(__file__).resolve()),'predict','--directory',str(directory),'--sample-sha',sample_sha,'--gates',str(gates),'--gates-sha',gs,'--truth-sha',truth_sha,'--out',str(p)],check=True,timeout=60)
    q=score(directory,sample_sha,truth,truth_sha,p,gs);write(out/'aggregate.json',q);return q
def cli():
    a=argparse.ArgumentParser();sub=a.add_subparsers(dest='op',required=True)
    for op in ('template','freeze','predict','diagnose'):
        p=sub.add_parser(op);p.add_argument('--directory',type=Path,required=True);p.add_argument('--sample-sha',required=True);p.add_argument('--out',type=Path,required=True)
        if op=='freeze':p.add_argument('--review',type=Path,required=True)
        if op in ('predict','diagnose'):p.add_argument('--truth-sha',required=True)
        if op=='predict':p.add_argument('--gates',type=Path,required=True);p.add_argument('--gates-sha',required=True)
        if op=='diagnose':p.add_argument('--truth',type=Path,required=True)
    q=vars(a.parse_args());op=q.pop('op');r={'template':template,'freeze':freeze,'predict':predictions,'diagnose':diagnose}[op](**q)
    if r is not None:print(json.dumps(r,indent=2,allow_nan=False))
if __name__=='__main__':cli()
