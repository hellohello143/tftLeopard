"""Current Set 19 visual-only short diagnostic; local files, no live acquisition."""
from __future__ import annotations
import argparse, collections, datetime, hashlib, importlib.util, io, json, math, os, re, shutil, statistics, subprocess, sys, tempfile, time
from fractions import Fraction
from pathlib import Path
from PIL import Image
import PIL
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
DIRECT=ROOT/'tft-public-footage/native-direct'
EDITORIAL=ROOT/'tft-vnext-train/modern-hud-qa/editorial-resize-diagnostic/replay.py'
HISTORICAL=ROOT/'tft-vnext-train/first-video-diagnostic/video_hud_bench.py'
DEPENDENCIES={EDITORIAL:'5bcd0442d33a9a6402637cb08135dad11f0ebd9e52a99e2e9d659ddf7bb5fc34',HISTORICAL:'38bd48b9bf1a047502a59591f0dfc4a0dc0f29d6a83fdc05152fd1b98c1ed634'}
SCOPE='current_set19_private_visual_diagnostic_v1'
FIELDS=('phase.round_raw','lobby.level','economy.gold')
STATUSES=('readable','hidden','occluded','unreadable','ambiguous','not_applicable')
MAX_BYTES=512*1024*1024
def need(ok,msg):
    if not ok: raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def sha_file(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()
def utc():return datetime.datetime.now(datetime.UTC).isoformat()
def digest_ok(x):return isinstance(x,str) and bool(re.fullmatch('[0-9a-f]{64}',x))
def read(p,expected=None):
    need(p.is_file() and not p.is_symlink() and p.stat().st_size<=2_000_000,'invalid JSON receipt')
    raw=p.read_bytes()
    if expected is not None:need(digest_ok(expected) and sha(raw)==expected,'receipt digest mismatch')
    def pairs(a):
        d={}
        for k,v in a:need(k not in d,'duplicate JSON key');d[k]=v
        return d
    return json.loads(raw,object_pairs_hook=pairs,parse_constant=lambda _:(_ for _ in ()).throw(ValueError('non-finite JSON')))
def write(p,data):
    with os.fdopen(os.open(p,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600),'w') as f:json.dump(data,f,indent=2,allow_nan=False);f.write('\n')
def dep(path,label):
    need(sha_file(path)==DEPENDENCIES[path],'existing helper changed')
    spec=importlib.util.spec_from_file_location(label,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def safe(root,name):
    p=Path(name);need(not p.is_absolute() and '..' not in p.parts and len(p.parts)>0,'unsafe media path')
    for i in range(1,len(p.parts)+1):need(not root.joinpath(*p.parts[:i]).is_symlink(),'symlink media path')
    q=root/p;need(q.is_file() and q.resolve().is_relative_to(root.resolve()) and 0<q.stat().st_size<=MAX_BYTES,'media missing/outside bound')
    return q
def valid_box(b,w,h):
    return type(b) is list and len(b)==4 and all(type(v) is int for v in b) and 0<=b[0]<b[2]<=w and 0<=b[1]<b[3]<=h
def admit(d):
    need(d.get('scope')==SCOPE and d.get('kind') in ('timestamped_screenshots','video_excerpt'),'current short diagnostic scope required')
    r=d.get('rights',{});need(r.get('authorized_local_visual_source') is True and r.get('private_diagnostic') is True and all(r.get(k) is False for k in ('training','qualifying_evaluation','redistribution')),'private-only authorization required')
    g=d.get('game',{});need(g.get('platform')=='global_pc' and type(g.get('set')) is int and g['set']==19,'current global-PC Set19 source required')
    try:dt=datetime.date.fromisoformat(g['capture_date'])
    except (ValueError,TypeError,KeyError):raise ValueError('recorded capture date required')
    need(datetime.date(2026,12,2)<=dt<=datetime.date(2026,12,31),'not a December 2026 live-Set19 capture claim')
    need(g.get('patch_status') in ('source_claimed','unknown','same_session_evidence') and ((g.get('patch') is None)==(g['patch_status']=='unknown')),'explicit patch uncertainty required')
    need(d.get('route') in ('as_delivered','resize640_opt_in'),'route must be fixed before labels')
    need(d.get('declared_source_family') and isinstance(d['declared_source_family'],str),'source-family grouping required')
def screenshot_rows(d,root):
    rows=d.get('frames',[])
    need(type(rows) is list and 2<=len(rows)<=11,'2–11 ordered screenshot occurrences required')
    previous=None;req0=None
    for k,r in enumerate(rows):
        req=r.get('requested_playback_ms');obs=r.get('observed_playback_ms');unc=r.get('observed_uncertainty_ms')
        need(all(type(x) is int for x in (req,obs,unc)) and 0<=req<=86_400_000 and 0<=obs<=86_400_000 and 0<=unc<=1000,'invalid displayed-clock receipt')
        if req0 is None:req0=req
        need(req==req0+k*1000 and obs>=0 and abs(obs-req)<=1000+unc and (previous is None or obs>previous),'timestamps out of order or not near predeclared one-second request')
        previous=obs
        need(r.get('display_confirmed_settled') is True,'buffering/ad/uncertain screenshot refused')
        p=safe(root,r['file']);need(p.stat().st_size<=32*1024*1024,'screenshot byte bound');raw=p.read_bytes();need(digest_ok(r.get('sha256')) and sha(raw)==r['sha256'],'screenshot source digest mismatch')
        with Image.open(io.BytesIO(raw)) as z:
            need(z.format in ('PNG','JPEG','WEBP') and not getattr(z,'is_animated',False) and z.width*z.height<=12_000_000,'static raster only')
            im=z.convert('RGB')
        b=r['player_viewport_xyxy'];need(valid_box(b,im.width,im.height),'invalid observed player viewport')
        inner=im.crop(b)
        clock={'kind':'displayed_playback_clock_not_pts','requested_playback_ms':req,'observed_playback_ms':obs,'observed_uncertainty_ms':unc}
        yield inner,{'full_source_sha256':r['sha256'],'full_source_rgb_sha256':sha(im.tobytes()),'full_raster_size':list(im.size),'player_viewport_xyxy':b,'clock':clock}
def video_rows(d,root):
    m=d.get('video',{});p=safe(root,m['file']);need(digest_ok(m.get('sha256')) and sha_file(p)==m['sha256'],'video bytes mismatch')
    start=m.get('start_seconds');need(type(start) is int and 0<=start<=120,'bounded source excerpt required')
    h=dep(HISTORICAL,'leopard_existing_video_helpers')
    # Immutable same-byte local snapshot before inspection/decode; no audio extraction/download.
    with tempfile.TemporaryDirectory(prefix='leopard-current-local-video-') as tmp:
        snap=Path(tmp)/('clip'+p.suffix.lower());shutil.copyfile(p,snap)
        need(sha_file(snap)==m['sha256'],'video snapshot bytes mismatch');probe=h.native_probe(snap)
        # native_probe requires precisely one video stream, no audio or auxiliary tracks.
        first=None;prev=None;count=0
        from contextlib import closing
        with closing(h.samples(snap,1.0)) as gen:
            for pts,tb,im in gen:
                t=pts*tb
                if first is None:first=t
                need(prev is None or t>prev,'nonmonotonic decoder sample')
                prev=t
                if t-first<start:continue
                if t-first>=start+10:break
                need(count<11 and im.width*im.height<=12_000_000,'decoded sample bound')
                count+=1;im=im.convert('RGB');frac=Fraction(tb)
                yield im,{'full_source_sha256':m['sha256'],'full_source_rgb_sha256':sha(im.tobytes()),'full_raster_size':list(im.size),'player_viewport_xyxy':[0,0,im.width,im.height],'clock':{'kind':'container_presentation_pts','pts':pts,'time_base':[frac.numerator,frac.denominator],'pts_seconds':[t.numerator,t.denominator]},'stream_probe':probe}
        need(2<=count<=11 and sha_file(snap)==m['sha256'] and sha_file(p)==m['sha256'],'short source changed or insufficient selected frames')
def route(im,mode):
    if mode=='resize640_opt_in':
        need(abs(im.width*9-im.height*16)<=16,'opt-in resize requires complete 16:9 viewport, no guessed region')
        need(PIL.__version__=='13.0.0','deterministic resize version changed')
        im=im.resize((640,360),Image.Resampling.LANCZOS)
    return im
def prepare(manifest,root,out):
    d=read(manifest);admit(d);need(not out.exists(),'new output directory required')
    out.mkdir(mode=0o700)
    rows=[];seen=set()
    for ordinal,(im,meta) in enumerate((screenshot_rows if d['kind']=='timestamped_screenshots' else video_rows)(d,root)):
        clock=meta['clock'];inner_size=list(im.size);im=route(im,d['route'])
        name=f'f{ordinal:03}.png';p=out/name;im.save(p);p.chmod(0o600)
        occ=sha(json.dumps([meta['full_source_sha256'],clock,ordinal],sort_keys=True,separators=(',',':')).encode());need(occ not in seen,'duplicate occurrence');seen.add(occ)
        rows.append(meta|{'occurrence_id':occ,'file':name,'analysis_raster_size':list(im.size),'original_viewport_size':inner_size,'png_sha256':sha_file(p),'analysis_rgb_sha256':sha(im.tobytes())})
    need(2<=len(rows)<=11,'insufficient short samples')
    receipt={'schema':'current_visual_samples_v1','scope':SCOPE,'source_manifest_sha256':sha_file(manifest),'source_kind':d['kind'],'route':d['route'],'frames':rows}
    write(out/'samples.json',receipt);sample_sha=sha_file(out/'samples.json')
    template={'schema':'current_visual_manual_review_v1','sample_sha256':sample_sha,'reviewer':'REPLACE','frames':[{'occurrence_id':r['occurrence_id'],'fields':{f:{'status':'unreviewed','value':None,'roi_xyxy':None,'reason':'REPLACE'} for f in FIELDS}} for r in rows]}
    write(out/'review-template.json',template)
    return {'sample_sha256':sample_sha,'sample_count':len(rows),'source_kind':d['kind'],'next':'blind review template then freeze'}
def load_samples(directory,expected):
    d=read(directory/'samples.json',expected);need(d['schema']=='current_visual_samples_v1' and d['scope']==SCOPE and d['source_kind'] in ('timestamped_screenshots','video_excerpt') and d['route'] in ('as_delivered','resize640_opt_in'),'sample receipt scope mismatch')
    rows=d['frames'];need(2<=len(rows)<=11 and len({r['occurrence_id'] for r in rows})==len(rows),'duplicate or incomplete occurrence list')
    images=[]
    for r in rows:
        p=safe(directory,r['file']);need(sha_file(p)==r['png_sha256'],'sample PNG changed')
        with Image.open(p) as x:need(x.format=='PNG' and x.mode=='RGB' and list(x.size)==r['analysis_raster_size'],'sample shape/mode changed');im=x.copy()
        need(sha(im.tobytes())==r['analysis_rgb_sha256'],'sample RGB changed');images.append(im)
    return d,images
def valid_value(f,v):
    if f==FIELDS[0]:return isinstance(v,str) and bool(re.fullmatch('[1-9]-[1-9]',v))
    return type(v) is int and (1<=v<=11 if f==FIELDS[1] else 0<=v<=9999)
def freeze(directory,sample_sha,review,out):
    d,ims=load_samples(directory,sample_sha);g=read(review)
    need(g.get('schema')=='current_visual_manual_review_v1' and g.get('sample_sha256')==sample_sha and isinstance(g.get('reviewer'),str) and g['reviewer'] not in ('','REPLACE'),'blind review identity/sample binding required')
    need(len(g['frames'])==len(d['frames']),'review missing occurrences')
    for row,ref,im in zip(d['frames'],g['frames'],ims):
        need(row['occurrence_id']==ref['occurrence_id'] and set(ref['fields'])==set(FIELDS),'wrong occurrence/field membership')
        for f,v in ref['fields'].items():
            s=v['status'];b=v['roi_xyxy'];need(s in STATUSES,'unreviewed/unknown label state')
            need((s=='readable')==valid_value(f,v['value']) and (s=='readable' or v['value'] is None),'invalid typed review value')
            need(isinstance(v['reason'],str) and 0<len(v['reason'])<=300 and v['reason']!='REPLACE','review reason required')
            if s=='readable':need(valid_box(b,im.width,im.height),'visible ROI must fit reviewed analysis raster');v['roi_rgb_sha256']=sha(im.crop(b).tobytes())
            else:need(b is None,'nonreadable ROI omitted in minimal review contract');v['roi_rgb_sha256']=None
    g['frozen_utc']=utc();g['source_kind']=d['source_kind'];g['route']=d['route'];g['frozen_before_predictions']=True
    write(out,g);return {'truth_sha256':sha_file(out),'reviewed_occurrences':len(g['frames'])}
def predict(directory,sample_sha,truth_sha,out):
    need(digest_ok(truth_sha) and not out.exists(),'pre-frozen manual review digest or existing output')
    d,ims=load_samples(directory,sample_sha);e=dep(EDITORIAL,'leopard_existing_editorial_helpers');e.validate_pins()
    sys.path.insert(0,str(DIRECT));import native720_viewport_exact as high;import lowres_source_v32_exact as low
    # Both routes share the same one-policy compact PP setup. Configure once; no truth opened.
    low.configure()
    rows=[]
    for r,im in zip(d['frames'],ims):
        fn=low.predict if im.size==(640,360) else high.predict
        t=time.perf_counter_ns();z=fn(im);ms=(time.perf_counter_ns()-t)/1e6
        need(set(z['fields'])==set(FIELDS) and z.get('game_state') is None,'unexpected model scope')
        rows.append({'occurrence_id':r['occurrence_id'],'analysis_rgb_sha256':r['analysis_rgb_sha256'],'status':z['status'],'elapsed_ms':ms,'fields':{f:z['fields'][f]['value'] for f in FIELDS}})
    write(out,{'schema':'current_visual_predictions_v1','sample_sha256':sample_sha,'pre_frozen_truth_sha256':truth_sha,'rows':rows,'candidate_only':True})
def score_status(f,label,value):
    s=label['status'];need(s in STATUSES,'invalid status')
    if s=='readable':
        need(valid_value(f,label['value']),'invalid truth literal')
        return 'abstain_readable' if value is None else 'correct' if type(value)==type(label['value']) and value==label['value'] else 'wrong'
    need(label['value'] is None,'nonreadable has value')
    return s+('_withheld' if value is None else '_candidate')
def validate_frozen(directory,sample_sha,truth,truth_sha):
    d,ims=load_samples(directory,sample_sha);g=read(truth,truth_sha)
    need(g.get('schema')=='current_visual_manual_review_v1' and g.get('frozen_before_predictions') is True and g.get('frozen_utc') and g.get('sample_sha256')==sample_sha and g.get('source_kind')==d['source_kind'] and g.get('route')==d['route'],'frozen review invalid')
    need(len(g['frames'])==len(ims),'frozen reference membership mismatch')
    for row,t,im in zip(d['frames'],g['frames'],ims):
        need(row['occurrence_id']==t['occurrence_id'] and set(t['fields'])==set(FIELDS),'frozen occurrence membership mismatch')
        for f,v in t['fields'].items():
            status=v.get('status');need(status in STATUSES,'invalid frozen review status')
            if status=='readable':
                b=v['roi_xyxy'];need(valid_value(f,v['value']) and valid_box(b,im.width,im.height) and v['roi_rgb_sha256']==sha(im.crop(b).tobytes()),'frozen visible value or ROI invalid')
            else:need(v['value'] is None and v['roi_xyxy'] is None and v['roi_rgb_sha256'] is None,'nonreadable frozen reference invalid')
    return d,ims,g
def score(directory,sample_sha,truth,truth_sha,predictions):
    d,ims,g=validate_frozen(directory,sample_sha,truth,truth_sha);p=read(predictions)
    need(g['frozen_before_predictions'] is True and g['sample_sha256']==p['sample_sha256']==sample_sha and p['pre_frozen_truth_sha256']==truth_sha and g['source_kind']==d['source_kind'] and g['route']==d['route'] and p['candidate_only'] is True,'review/prediction binding mismatch')
    need(len(g['frames'])==len(p['rows'])==len(ims),'output membership mismatch')
    c=collections.defaultdict(collections.Counter);routes=collections.Counter()
    for r,t,z,im in zip(d['frames'],g['frames'],p['rows'],ims):
        need(r['occurrence_id']==t['occurrence_id']==z['occurrence_id'] and r['analysis_rgb_sha256']==z['analysis_rgb_sha256'] and set(t['fields'])==set(z['fields'])==set(FIELDS),'unbound model/reference occurrence')
        routes[z['status']]+=1
        for f,v in t['fields'].items():
            if v['status']=='readable':
                b=v['roi_xyxy'];need(valid_box(b,im.width,im.height) and v['roi_rgb_sha256']==sha(im.crop(b).tobytes()),'ROI digest changed')
            c[f][score_status(f,v,z['fields'][f])]+=1
    total=collections.Counter()
    for a in c.values():total.update(a)
    n=total['correct']+total['wrong']+total['abstain_readable'];times=[z['elapsed_ms'] for z in p['rows']]
    return {'schema':'current_visual_short_aggregate_v1','scope':SCOPE,'source_kind':d['source_kind'],'route':d['route'],'occurrences':len(ims),'unique_analysis_pixels':len({r['analysis_rgb_sha256'] for r in d['frames']}),'sample_sha256':sample_sha,'truth_sha256':truth_sha,'prediction_sha256':sha_file(predictions),'readable':n,'correct':total['correct'],'wrong':total['wrong'],'abstain_readable':total['abstain_readable'],'readable_accuracy':total['correct']/n if n else None,'by_field':{f:dict(c[f]) for f in FIELDS},'routes':dict(routes),'predecoded_single_pass_ms':{'median':statistics.median(times),'maximum':max(times)},'qualification':False,'continuous_native_video_or_event_timing_claimed':False,'training':False,'source_group_independence_claimed':False}
def main():
    a=argparse.ArgumentParser(description=__doc__);s=a.add_subparsers(dest='op',required=True)
    q=s.add_parser('prepare')
    for k in ('manifest','root','out'):q.add_argument('--'+k,type=Path,required=True)
    q=s.add_parser('freeze')
    for k in ('directory','review','out'):q.add_argument('--'+k,type=Path,required=True)
    q.add_argument('--sample-sha',required=True)
    for op in ('predict','diagnose'):
        q=s.add_parser(op);q.add_argument('--directory',type=Path,required=True);q.add_argument('--sample-sha',required=True);q.add_argument('--truth-sha',required=True);q.add_argument('--out',type=Path,required=True)
        if op=='diagnose':q.add_argument('--truth',type=Path,required=True)
    p=vars(a.parse_args());op=p.pop('op')
    if op=='prepare':print(json.dumps(prepare(**p),indent=2))
    elif op=='freeze':print(json.dumps(freeze(**p),indent=2))
    elif op=='predict':predict(**p)
    else:
        # Single command after blind freeze; predict subprocess never receives truth path.
        out=p['out'];need(not out.exists(),'diagnostic output must be new');truth=p['truth'];validate_frozen(p['directory'],p['sample_sha'],truth,p['truth_sha'])
        out.mkdir(mode=0o700);pred=out/'private-predictions.json'
        subprocess.run([sys.executable,'-B',str(__file__),'predict','--directory',str(p['directory']),'--sample-sha',p['sample_sha'],'--truth-sha',p['truth_sha'],'--out',str(pred)],check=True,timeout=60)
        result=score(p['directory'],p['sample_sha'],truth,p['truth_sha'],pred);write(out/'aggregate.json',result);print(json.dumps(result,indent=2))
if __name__=='__main__':main()
