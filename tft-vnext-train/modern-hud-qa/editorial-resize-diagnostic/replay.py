"""Local, private single-pass editorial HUD diagnostic, two explicitly different routes."""
from __future__ import annotations
import argparse, collections, hashlib, json, os, statistics, sys, time
from pathlib import Path
from PIL import Image
import PIL
ROOT=Path(__file__).resolve().parents[3]
DIRECT=ROOT/'tft-public-footage/native-direct'
FIELDS={'stage':'phase.round_raw','level':'lobby.level','gold':'economy.gold'}
PINS={
'native720_viewport_exact.py':'82048529bd00088d89ff357888af6f6b03ce31d8f495ccec53ce28bee7368c9e',
'native720_viewport_router.py':'b311f2d5b75c03c24862f45cca034322231c60e0621b3ba5963d7f24a7ccfe05',
'native720_stage_track_fallback.py':'09779cf1f2018b0ec8c2fd01988f7bfd5c4d941344ead069f1b2501a185ee71c',
'lowres_source_v32_exact.py':'703dc49347a68af371b7ceb1235b9189fd6bd549e4324d519725337fdd58d645',
'lowres_exact_geometry.py':'96c17daaa82a3aa885097449ac2e2c33e7fe36c3a5a4be79c476ad7048e0f4f0',
'lowres_source_predictor.py':'84ee38e415e4c6bf6309a8086f0e40eb587c13d7098f776ff57b84c9e6f1813e',
'lowres_source_v3.py':'45ec51262287ef4c0649637983837b9ea981d8e8955ab472e96d9ad772c8b0c5',
'lowres_source_v31.py':'7a12bff724deded1c3662b5a3d5c828ae77839d55af3187d9c4aea789c6c5234',
'native_direct_predictor.py':'f6c6d22592010bbc9835b5f40a9f7ab54ad6cb3ebcc9951b8dbb1dfd50bcf8f0',
'compact_pp_worker.py':'dd91fab803a930b80e2e0dff696b3be32731c5c12efa2b28923b9f09f917beca',
'roi_panel_guarded_predictor.py':'7c4c4130bfd294b0ff07f244c0dd5409fb04f71df93963cd362dee36313ff046',
'coin_anchor_predictor.py':'a771f85fe365e31cd63b72ebe591be108f1f120fcf7dfef86ba31e598d840a1d',
'token_groups.py':'2624d98076c2dbb46b41b835086ef5db84eede18168a72722099ba7ceb5f20b4',
'direct_fast_predictor.py':'ecd41499be7166c5e816a984c13e1d8978d38d706c9fd5caa757717e86151571',
'geometry.py':'16e2e64ac882ca5d5de89147b6ae24b28d63d02792410b5faa714d1081d9d902',
'../native-highres/predictor.py':'bbfce09aa2d3e7a0a9345ec68fbf5ab98b22ac5b131df227682bc4371e8e4737',
'../native-highres/predictor_v2.py':'68a946bbb84fc3d2e6194d8f77fd1fcc49268a4c9a8afc369ec80ffd4106c997'}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def digest_rgb(im):return hashlib.sha256(im.tobytes()).hexdigest()
def read(p):return json.loads(p.read_text())
def write(p,data,private=True):
    flags=os.O_CREAT|os.O_EXCL|os.O_WRONLY
    with os.fdopen(os.open(p,flags,0o600 if private else 0o644),'w') as f:json.dump(data,f,indent=2,allow_nan=False);f.write('\n')
def validate_pins():
    for n,h in PINS.items():
        if sha(DIRECT/n)!=h:raise ValueError('model source pin mismatch: '+n)
    if PIL.__version__!='13.0.0':raise ValueError('transform Pillow version mismatch')
def safe_source(base,name):
    p=Path(name)
    if p.is_absolute() or '..' in p.parts:raise ValueError('unsafe source path')
    if any((base.joinpath(*p.parts[:i])).is_symlink() for i in range(1,len(p.parts)+1)):raise ValueError('symlink denied')
    q=base/p
    if not q.resolve().is_relative_to(base.resolve()) or not q.is_file():raise ValueError('source path outside approved root')
    return q
def predict(a):
    validate_pins()
    if a.output.exists():raise ValueError('one-pass output already exists')
    manifest=read(a.source_manifest);rows=manifest['new_sources'];assert len(rows)==4
    # No manual truth manifest is read during inference. Source manifest only provides paths and hashes.
    images=[]
    for r in rows:
        p=safe_source(a.image_root,r['file']);assert sha(p)==r['content_sha256']
        with Image.open(p) as z:assert z.size==(1024,576);im=z.convert('RGB')
        images.append((r['content_sha256'],im,im.resize((640,360),Image.Resampling.LANCZOS)))
    if len({h for h,_,_ in images})!=4:raise ValueError('duplicate source')
    sys.path.insert(0,str(DIRECT))
    import native720_viewport_exact as raw
    import lowres_source_v32_exact as low
    # Original high-quality router rejects 1024 images before OCR; do not configure
    # its unused backend or mutate the one-policy compact OCR worker twice.
    low.configure()
    results=[]
    for h,im,small in images:
        t=time.perf_counter_ns();x=raw.predict(im);raw_ms=(time.perf_counter_ns()-t)/1e6
        t=time.perf_counter_ns();y=low.predict(small);low_ms=(time.perf_counter_ns()-t)/1e6
        results.append({'source_sha256':h,'transformed_rgb_sha256':digest_rgb(small),'raw':x,'transformed':y,'raw_call_elapsed_ms':raw_ms,'transformed_call_elapsed_ms':low_ms})
    write(a.output,{'scope':'private output of exactly one call per image per route; raw 1024x576 and opt-in 640x360 transformed; never a verified fact','source_manifest_sha256':sha(a.source_manifest),'source_pins':PINS,'pillow':PIL.__version__,'results':results})
def score_one(pred,truth):
    c=collections.Counter();by={}
    for key,f in FIELDS.items():
        ref=truth[key];v=pred['fields'][f]['value']
        if ref['status']=='visible':s='abstain' if v is None else 'correct' if type(v)==type(ref['value']) and v==ref['value'] else 'wrong'
        elif ref['status']=='hidden':s='hidden_withheld' if v is None else 'hidden_false_candidate'
        else:raise ValueError('unknown reference status')
        c[s]+=1;by[key]=s
    return c,by
def score(a):
    p=read(a.predictions);native=read(a.raw_truth);small=read(a.transform_truth)
    if small['raw_label_sha256']!=sha(a.raw_truth):raise ValueError('transform truth not bound to original freeze')
    if hashlib.sha256(json.dumps(native['frames'],sort_keys=True,separators=(',',':')).encode()).hexdigest()!=native['label_and_roi_sha256']:raise ValueError('raw label digest mismatch')
    original={q['sha256']:q for q in native['frames']};derived={q['source_sha256']:q for q in small['frames']}
    observed={q['source_sha256'] for q in p['results']}
    if len(original)!=4 or len(derived)!=4 or set(original)!=set(derived) or set(original)!=observed or len(p['results'])!=4:raise ValueError('source membership mismatch')
    aggregate={}
    for mode,refs in [('raw',original),('transformed',derived)]:
        counts=collections.Counter();by=collections.defaultdict(collections.Counter);statuses=collections.Counter();times=[]
        for z in p['results']:
            h=z['source_sha256'];q=refs[h]
            if mode=='transformed':
                if q['transformed_rgb_sha256']!=z['transformed_rgb_sha256'] or not all(q['hud'][k]['transform_visibility_manually_confirmed'] for k in FIELDS):raise ValueError('transformed visibility or RGB binding missing')
            c,b=score_one(z[mode],q['hud']);counts.update(c)
            for k,v in b.items():by[k][v]+=1
            statuses[z[mode]['status']]+=1;times.append(z[mode+'_call_elapsed_ms'])
        aggregate[mode]={'counts':dict(counts),'by_field':{k:dict(v) for k,v in by.items()},'route_status':dict(statuses),'single_call_frame_ms':{'n':len(times),'median':round(statistics.median(times),3),'max':round(max(times),3),'not_warm_benchmark':True}}
    zero=sum(z['raw']['source_route']['reason']=='source_raster_outside_high_quality_bounds' for z in p['results'])
    out={'scope':'four dependent prelaunch publisher-resized static PC-layout stills in ONE conservative creator family; single manual rater before inference; no rights/patch/native/independence/qualification claim; no unit or shop model invoked','original_size':[1024,576],'derived_size':[640,360],'original_route':'unchanged native720_viewport_exact; min 1280x720','derived_route':'explicit deterministic PIL RGB Lanczos 640x360, then unchanged lowres_source_v32_exact; never native','pillow':p['pillow'],'source_count':4,'conservative_creator_groups':1,'visible_primary_hud_fields':9,'hidden_primary_hud_fields':3,'raw_route_quality_refusals':zero,'source_truth_sha256':sha(a.raw_truth),'transform_truth_sha256':sha(a.transform_truth),'private_prediction_sha256':sha(a.predictions),'manual_non_hud_reference_counts':{'visible_occupied_shop_name_price_pairs':sum(s['status']=='visible_occupied' for r in original.values() for s in r['shop_slots']),'visible_empty_shop_slots':sum(s['status']=='visible_empty' for r in original.values() for s in r['shop_slots']),'partial_shop_slots':sum(s['status']=='partial' for r in original.values() for s in r['shop_slots']),'coarse_visible_body_refs':sum(s['status']=='visible' for r in original.values() for s in r['coarse_visible_body_refs']),'partial_body_refs':sum(s['status']=='partial' for r in original.values() for s in r['coarse_visible_body_refs']),'trusted_body_identities':0,'not_scored_by_hud_only_model':True},'models':aggregate,'source_code_pins':p['source_pins'],'qualification_gate':False,'no_training':True}
    write(a.output,out,False);print(json.dumps(out,indent=2))
def main():
    p=argparse.ArgumentParser();sub=p.add_subparsers(dest='cmd',required=True)
    q=sub.add_parser('predict');q.add_argument('--source-manifest',type=Path,required=True);q.add_argument('--image-root',type=Path,required=True);q.add_argument('--output',type=Path,required=True)
    q=sub.add_parser('score');q.add_argument('--predictions',type=Path,required=True);q.add_argument('--raw-truth',type=Path,required=True);q.add_argument('--transform-truth',type=Path,required=True);q.add_argument('--output',type=Path,required=True)
    a=p.parse_args();(predict if a.cmd=='predict' else score)(a)
if __name__=='__main__':main()
