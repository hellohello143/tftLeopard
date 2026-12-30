"""Fail-closed local native-frame sampling and human OCR annotation staging.
Only verified local grants; never downloads, decodes audio, or labels from model outputs.
"""
import argparse,collections,hashlib,json,pathlib,re,sys
from fractions import Fraction
from PIL import Image
HERE=pathlib.Path(__file__).resolve().parent
BASE=HERE.parent.parent/'tft-intelligence'/'workstreams'
sys.path.insert(0,str(BASE/'acquisition'))
sys.path.insert(0,str(BASE/'vision'))
import ingest
from vision import samples
FIELDS=('phase.round_raw','lobby.level','economy.gold')
FIXFIELDS=('fixture.counter_text',)
SCOPES={'train':('analyze_local','train'),'calibration':('analyze_local','train','evaluate'),'test':('analyze_local','evaluate'),'fixture_smoke':('analyze_local','evaluate')}
def sha(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def dump(p,obj):pathlib.Path(p).write_text(json.dumps(obj,indent=2,sort_keys=True)+'\n')
def read(p):return json.loads(pathlib.Path(p).read_text())
def check_id(s):
    if not isinstance(s,str) or not re.fullmatch('[A-Za-z0-9_.:-]{1,128}',s) or s.lower() in ('unknown','unverified','none','null'):raise ValueError('explicit reviewed group identifiers required')
    return s

def preflight(plan,registry,fixture_only=False,require_all_splits=False):
    """Registry is a technical authorization fence, not proof of copyright ownership. Human evidence review required."""
    if not pathlib.Path(registry).is_file():raise ValueError('existing grant registry required')
    if not isinstance(plan,list) or not plan:raise ValueError('nonempty reviewed source plan required')
    conn=ingest.connect(registry);out=[];fence=collections.defaultdict(set)
    try:
      for row in plan:
        for key in ('grant_id','media_sha256','creator_group','match_group','split','rights_review_id','evidence_review_status','media_path'):
            if key not in row:raise ValueError('missing source-plan field '+key)
        if row['evidence_review_status']!='verified':raise ValueError('human verified visual rights evidence required')
        for key in ('grant_id','creator_group','match_group','rights_review_id'):check_id(row[key])
        split=row['split']
        if split not in SCOPES or (split=='fixture_smoke')!=fixture_only:raise ValueError('fixture/real split mismatch')
        path=pathlib.Path(row['media_path']).resolve()
        if not path.is_file():raise ValueError('local media file required')
        digest=ingest.hash_file(path)
        if digest!=row['media_sha256']:raise ValueError('source SHA-256 mismatch')
        grants=[]
        for scope in SCOPES[split]:
            g=next((x for x in ingest.allowed(conn,scope,fixtures=fixture_only) if x['grant_id']==row['grant_id'] and x['asset_id']=='sha256:'+digest),None)
            if not g:raise ValueError('no active scope '+scope+' for '+row['grant_id'])
            grants.append(g)
        g=grants[0]
        if g['dataset_class']!=('synthetic_fixture' if fixture_only else 'real'):raise ValueError('dataset class mismatch')
        tech=g['technical']
        if not fixture_only and tech['audio_present']:raise ValueError('real input must be verified silent or authorized video-only local derivative; separate derivative grant required')
        if not fixture_only:
            # Prevent any linked uploader, match, registry family, or exact file crossing split boundaries.
            for group,ident in [('creator',row['creator_group']),('match',row['match_group']),('family',g['family_key']),('asset',digest)]:
                fence[(group,check_id(ident))].add(split)
        out.append({**row,'media_path':str(path),'technical':tech,'dataset_class':g['dataset_class'],'family_key':g['family_key'],'authorized_scopes':g['scopes']})
      bad=[(k,sorted(v)) for k,v in fence.items() if len(v)>1]
      if bad:raise ValueError('cross-split source/group overlap: '+str(bad))
      if require_all_splits and set(r['split'] for r in out)!={'train','calibration','test'}:raise ValueError('all 3 distinct grouped real splits required for model train/calibrate/evaluate')
      if len({r['media_sha256'] for r in out})!=len(out):raise ValueError('duplicate source-plan media')
      return out
    finally:conn.close()

def sampling(plan,registry,out,interval,per_source_limit=200,fixture_only=False):
    rows=preflight(plan,registry,fixture_only)
    out=pathlib.Path(out);out.mkdir(parents=True,exist_ok=False);private=out/'private';private.mkdir()
    entries=[]
    for r in rows:
      p=pathlib.Path(r['media_path']);before=ingest.hash_file(p);gen=samples(p,interval)
      try:
        for index,(pts,tb,im) in enumerate(gen):
          if index>=per_source_limit:break
          if index>=1 and entries[-1]['source_sha256']==before and Fraction(pts)*tb<=Fraction(entries[-1]['pts'])*Fraction(entries[-1]['time_base']):raise ValueError('presentation order is not strictly increasing')
          im=im.convert('RGB')
          # Never resize; stored PTS rational and raw RGB byte digest.
          opaque=f'{before[:18]}_{index:05d}.png';file=private/opaque;im.save(file,format='PNG')
          entries.append({'source_sha256':before,'grant_id':r['grant_id'],'split':r['split'],'dataset_class':r['dataset_class'],'creator_group':r['creator_group'],'match_group':r['match_group'],'family_key':r['family_key'],'sample_index':index,'pts':int(pts),'time_base':str(tb),'presentation_time':str(Fraction(pts)*tb),'frame_size':list(im.size),'frame_rgb_sha256':hashlib.sha256(im.tobytes()).hexdigest(),'private_frame':opaque,'fields_to_review':list(FIXFIELDS if fixture_only else FIELDS)})
      finally:gen.close()
      if ingest.hash_file(p)!=before:raise ValueError('source changed during decode')
    dump(out/'review-inputs.json',entries)
    templates=[]
    for row in entries:
      for field in row['fields_to_review']:
        templates.append({k:row[k] for k in ('source_sha256','pts','time_base','sample_index','split','frame_size','frame_rgb_sha256')}|{'field':field,'roi_xyxy_native':None,'visibility':'unreviewed','value':None,'pixel_aspect_restore':None,'reviewer_id':None,'review_note':None})
    dump(out/'label-template.json',templates)
    dump(out/'sampling-report.json',{'dataset_class':'synthetic_fixture' if fixture_only else 'real','source_count':len(rows),'decoded_frames':len(entries),'review_opportunities':len(templates),'scope':'native video RGB only; manual field/POV review required; no truth from inference; private frames excluded from release','interval_seconds':interval,'max_frames_per_source':per_source_limit})
    return entries

def val_label(field,vis,val):
    if vis not in ('visible','hidden','unreadable'):raise ValueError('visibility must be human adjudicated')
    if vis!='visible':
        if val is not None:raise ValueError('never fill hidden/unreadable fields')
        return
    if field=='phase.round_raw' and (not isinstance(val,str) or not re.fullmatch(r'[1-9]-[1-9]',val)):raise ValueError('legacy stage grammar invalid; new layouts need versioned ontology')
    if field=='lobby.level' and (type(val) is not int or not 1<=val<=10):raise ValueError('level grammar invalid')
    if field=='economy.gold' and (type(val) is not int or not 0<=val<=999):raise ValueError('gold grammar invalid')
    if field=='fixture.counter_text' and (not isinstance(val,str) or not re.fullmatch('[0-9]{2}',val)):raise ValueError('fixture-only value invalid')

def freeze(plan,registry,reviewdir,labels_path,output,fixture_only=False,second_labels_path=None):
    active=preflight(plan,registry,fixture_only)
    source_index={r['media_sha256']:r for r in active}
    reviewdir=pathlib.Path(reviewdir);inputs=read(reviewdir/'review-inputs.json');labels=read(labels_path)
    by={(x['source_sha256'],x['pts'],x['time_base'],x['field']):x for x in labels}
    if len(by)!=len(labels):raise ValueError('duplicate labels')
    expected={(r['source_sha256'],r['pts'],r['time_base'],f) for r in inputs for f in r['fields_to_review']}
    if set(by)!=expected:raise ValueError('must annotate every planned field or mark unreadable; no selective deletion')
    result=[];forbidden={'candidate','prediction','ocr_score','confidence','score','raw_sequence'}
    for r in inputs:
      src=source_index[r['source_sha256']]
      if src['split']!=r['split'] or src['grant_id']!=r['grant_id']:raise ValueError('review input source no longer matches grant/split')
      with Image.open(reviewdir/'private'/r['private_frame']) as im:im=im.convert('RGB')
      assert list(im.size)==r['frame_size']
      if hashlib.sha256(im.tobytes()).hexdigest()!=r['frame_rgb_sha256']:raise ValueError('sampled frame pixel digest changed')
      for field in r['fields_to_review']:
        x=by[(r['source_sha256'],r['pts'],r['time_base'],field)]
        if forbidden.intersection(x):raise ValueError('annotation schema must not contain model predictions')
        for k in ('split','frame_size','frame_rgb_sha256','sample_index'):
            if x[k]!=r[k]:raise ValueError('annotation is not bound to reviewed frame')
        check_id(x['reviewer_id']);vis=x['visibility'];v=x['value'];val_label(field,vis,v)
        box=x['roi_xyxy_native'];aspect=x['pixel_aspect_restore']
        if not isinstance(box,list) or len(box)!=4 or any(type(z) is not int for z in box) or not(0<=box[0]<box[2]<=im.width and 0<=box[1]<box[3]<=im.height):raise ValueError('native ROI required even for hidden/unreadable: expected field location')
        if not isinstance(aspect,(float,int)) or not .25<=aspect<=4:raise ValueError('explicit reviewed display pixel-aspect restore required')
        digest=hashlib.sha256(im.crop(box).tobytes()).hexdigest()
        result.append({**x,'roi_rgb_sha256':digest,'grant_id':r['grant_id'],'dataset_class':r['dataset_class'],'creator_group':r['creator_group'],'match_group':r['match_group'],'family_key':r['family_key'],'private_frame':r['private_frame']})
    # Exact same-field pixels crossing splits flagged as duplicate, not an independent opportunity.
    seen=collections.defaultdict(set)
    for x in result:
      if x['visibility']=='visible':seen[(x['field'],x['roi_rgb_sha256'])].add(x['split'])
    collisions=[{'field':k[0],'roi_rgb_sha256':k[1],'splits':sorted(v)} for k,v in seen.items() if len(v)>1]
    if collisions:raise ValueError('exact visible ROI duplication across splits; review grouped leakage: '+str(collisions[:8]))
    second_status='not_provided'
    if second_labels_path is not None:
        second=read(second_labels_path); second_by={(v['source_sha256'],v['pts'],v['time_base'],v['field']):v for v in second}
        required={(v['source_sha256'],v['pts'],v['time_base'],v['field']) for v in result if v['split'] in ('calibration','test')}
        if len(second_by)!=len(second) or set(second_by)!=required:raise ValueError('second-rater coverage required on all calibration/test rows')
        for v in result:
            key=(v['source_sha256'],v['pts'],v['time_base'],v['field'])
            if key not in required:continue
            other=second_by[key];check_id(other['reviewer_id'])
            if other['reviewer_id']==v['reviewer_id']:raise ValueError('second rater must be independent identity')
            for key_name in ('value','visibility','frame_rgb_sha256','roi_xyxy_native','pixel_aspect_restore'):
                if other[key_name]!=v[key_name]:raise ValueError('independent rater conflict; adjudicate before freeze')
        second_status='all_calibration_test_agree'
    output=pathlib.Path(output);output.mkdir(parents=True,exist_ok=False)
    dump(output/'frozen-annotations.json',result)
    dump(output/'prediction-inputs.json',[{k:v for k,v in x.items() if k not in ('value','visibility','reviewer_id','review_note')} for x in result])
    dump(output/'freeze-report.json',{'dataset_class':'synthetic_fixture' if fixture_only else 'real','annotations':len(result),'split_counts':dict(collections.Counter(x['split'] for x in result)),'visibility_counts':dict(collections.Counter(x['visibility'] for x in result)),'annotation_sha256':sha(output/'frozen-annotations.json'),'prediction_inputs_sha256':sha(output/'prediction-inputs.json'),'review_input_sha256':sha(reviewdir/'review-inputs.json'),'exact_visible_crop_split_collisions':collisions,'second_rater_status':second_status,'train_ready':not fixture_only and set(r['split'] for r in result)=={'train','calibration','test'} and second_status=='all_calibration_test_agree'})
    return result

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--plan',required=True);ap.add_argument('--registry',required=True);ap.add_argument('--fixture-only',action='store_true')
    sub=ap.add_subparsers(dest='cmd',required=True)
    s=sub.add_parser('sample');s.add_argument('--output',required=True);s.add_argument('--interval',type=float,default=8);s.add_argument('--limit',type=int,default=200)
    f=sub.add_parser('freeze');f.add_argument('--reviewdir',required=True);f.add_argument('--labels',required=True);f.add_argument('--output',required=True);f.add_argument('--second-labels')
    a=ap.parse_args();plan=read(a.plan)
    if a.cmd=='sample':sampling(plan,a.registry,a.output,a.interval,a.limit,a.fixture_only)
    else:freeze(plan,a.registry,a.reviewdir,a.labels,a.output,a.fixture_only,a.second_labels)
