"""Opt-in local candidate OCR. No media fetch, live-game decision, or gameplay label promotion."""
import argparse,hashlib,io,json,os,sqlite3,sys,re,math
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
os.environ.setdefault('OMP_NUM_THREADS','1');os.environ.setdefault('OPENBLAS_NUM_THREADS','1')
HERE=Path(__file__).resolve().parent; BASE=HERE.parent; PROJECT=BASE.parent/'tft-intelligence'
FIELDS={'phase.round_raw':r'[1-9]-[1-9]','lobby.level':r'(?:[1-9]|10)','economy.gold':r'(?:0|[1-9][0-9]{0,2})'}
LAYOUT='legacy_square_640x640_reviewed'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def rgbhash(im):return hashlib.sha256(f'RGB:{im.width}x{im.height}:'.encode()+im.convert('RGB').tobytes()).hexdigest()
def pinned(directory,entries,needed):
    by={x['path']:x for x in entries}
    out={}
    for n in needed:
        p=directory/n
        if n not in by or not p.is_file() or p.stat().st_size!=by[n]['bytes'] or sha(p)!=by[n]['sha256']:raise ValueError('model artifact missing or hash mismatch: '+n)
        out[n]=by[n]['sha256']
    return out
def load_reader(model):
    if model=='sequence':
        d=BASE/'sequence-ocr';m=d/'public-safe-manifest.json';meta=json.loads(m.read_text())
        needed=['tiny-variant/stage-weights.npz','tiny-variant/numeric-weights.npz','gold-variant/numeric-weights.npz']
        hashes=pinned(d,meta['files'],needed+['gold_agreement_predictor.py','tiny_predictor.py','gold_predictor.py','predictor.py','train_ocr.py'])
        sys.path.insert(0,str(d));from gold_agreement_predictor import predict_crop
    elif model=='pretrained':
        d=BASE/'pretrained-ocr';m=d/'model-manifest.json';meta=json.loads(m.read_text())
        hashes=pinned(d,[{**x,'path':x['name']} for x in meta['models']],['PP-OCRv6_rec_tiny.onnx']);hashes.update({n:sha(d/n) for n in ['adapter.py','probe.py']})
        sys.path.insert(0,str(d));from adapter import predict_crop
    else:raise ValueError('unsupported experimental reader')
    return predict_crop,{'reader':model,'model_manifest_sha256':sha(m),'artifacts_sha256':hashes,'selection_rule':'sequence tiny stage/level, tiny+wide exact gold agreement; pretrained tiny separate arm; never union guesses'}
def authorize(registry,grant_id,digest):
    if not registry or not grant_id or not Path(registry).is_file():raise ValueError('actual local source requires existing reviewed rights registry and grant ID')
    sys.path.insert(0,str(PROJECT/'workstreams/acquisition'));from ingest import allowed
    with sqlite3.connect(Path(registry).resolve().as_uri()+'?mode=ro',uri=True) as c:
        hits=[g for g in allowed(c,'analyze_local',False) if g['grant_id']==grant_id and g['asset_id']=='sha256:'+digest and g['dataset_class']=='real']
    if len(hits)!=1:raise ValueError('no active matching real completed-game analyze_local grant')
    return hits[0]
def compatible(field,im):
    w,h=im.size
    return h==19 and w in ({25,26} if field=='phase.round_raw' else {35} if field=='lobby.level' else {21})
def observe(crop,field,reader,model_info,*,source_sha,roi,layout,visibility,source_class,profile_sha=None,source_pts=None,grant_id=None):
    if field not in FIELDS:raise ValueError('unsupported field')
    if visibility not in ('visible_region_reviewed','occluded_reviewed','unknown'):raise ValueError('unsafe visibility value')
    if source_class not in ('synthetic_demo','authorized_completed_local'):raise ValueError('source class invalid')
    if source_class=='authorized_completed_local' and (not grant_id or not profile_sha):raise ValueError('actual source requires grant and source-bound reviewed profile')
    base={'schema':'atlas.experimental_candidate/1','field':field,'source_sha256':source_sha,'source_digest_kind':'generated_RGB_bytes' if source_class=='synthetic_demo' else 'file_sha256','source_pts':source_pts,'source_class':source_class,'roi_xyxy':roi,'roi_rgb_sha256':rgbhash(crop),'profile_sha256':profile_sha,'layout':layout,'visibility':visibility,'grant_id':grant_id,'model':model_info,'candidate_only':True,'confirmed_gameplay':False,'retrospective_only':True,'training_or_publication_authorized':False}
    if visibility!='visible_region_reviewed':return {**base,'value':None,'score':None,'reason':'reviewed_occluded_or_unknown_visibility'}
    if layout!=LAYOUT or not compatible(field,crop):return {**base,'value':None,'score':None,'reason':'unsupported_or_unreviewed_legacy_geometry'}
    d=reader(crop.convert('RGB'),field);v=d.get('value');s=d.get('score')
    if v is not None and ((field=='phase.round_raw' and type(v) is not str) or (field!='phase.round_raw' and type(v) is not int) or not re.fullmatch(FIELDS[field],str(v))):v=None;reason='invalid_typed_candidate'
    else:reason=d.get('reason') or ('candidate_only' if v is not None else 'reader_abstained')
    if s is not None and (type(s) not in (int,float) or not math.isfinite(s) or not 0<=s<=1):s=None;v=None;reason='invalid_model_score'
    if v is not None and s is None:v=None;reason='missing_model_score'
    # Limit public fields: don't retain raw strings containing names/chat from an arbitrary crop.
    return {**base,'value':v,'score':s,'reason':reason,'score_type':d.get('score_type','uncalibrated_synthetic_or_model_score_not_real_TFT_probability')}
def demo(model):
    r,m=load_reader(model);cases=[]
    for field,text,w,xy in [('phase.round_raw','3-2',26,(4,1)),('lobby.level','7',35,(15,6)),('economy.gold','10',21,(0,6)),('economy.gold','0',21,(0,6))]:
        im=Image.new('RGB',(w,19),(12,18,26));ImageDraw.Draw(im).text(xy,text,font=ImageFont.load_default(),fill=(245,231,174))
        digest=hashlib.sha256(im.tobytes()).hexdigest()
        p=observe(im,field,r,m,source_sha=digest,roi=[0,0,w,19],layout=LAYOUT,visibility='visible_region_reviewed',source_class='synthetic_demo')
        cases.append({'generated_example_text':text,**p})
    return {'scope':'generated generic text, not actual footage, no accuracy claim','records':cases}
def local(model,source,profile,registry,grant_id):
    source=Path(source);profile=Path(profile)
    if source.stat().st_size>20_000_000:raise ValueError('local screenshot too large for this image-only demo')
    source_bytes=source.read_bytes();digest=hashlib.sha256(source_bytes).hexdigest()
    authorize(registry,grant_id,digest)
    profile_bytes=profile.read_bytes();profile_hash=hashlib.sha256(profile_bytes).hexdigest();cfg=json.loads(profile_bytes);needed={'source_sha256','layout','field','roi_xyxy','visibility'}
    if set(cfg)!=needed or cfg['source_sha256']!=digest:raise ValueError('invalid review profile or wrong source hash; no inference')
    im=Image.open(io.BytesIO(source_bytes)).convert('RGB')
    if im.size!=(640,640) or cfg['layout']!=LAYOUT:raise ValueError('this reader only supports externally reviewed legacy 640x640 geometry')
    xy=cfg['roi_xyxy']
    if len(xy)!=4 or any(type(v) is not int for v in xy) or not (0<=xy[0]<xy[2]<=im.width and 0<=xy[1]<xy[3]<=im.height):raise ValueError('invalid reviewed box')
    r,m=load_reader(model)
    result=observe(im.crop(tuple(xy)),cfg['field'],r,m,source_sha=digest,roi=xy,layout=cfg['layout'],visibility=cfg['visibility'],source_class='authorized_completed_local',grant_id=grant_id,profile_sha=profile_hash)
    authorize(registry,grant_id,digest)
    if sha(source)!=digest or sha(profile)!=profile_hash:raise ValueError('source or review profile changed during inference')
    return result
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--model',choices=['sequence','pretrained'],default='sequence');q=p.add_subparsers(dest='mode',required=True);q.add_parser('demo')
    l=q.add_parser('local');l.add_argument('--source',required=True);l.add_argument('--profile',required=True);l.add_argument('--registry',required=True);l.add_argument('--grant-id',required=True)
    a=p.parse_args();out=demo(a.model) if a.mode=='demo' else local(a.model,a.source,a.profile,a.registry,a.grant_id);print(json.dumps(out,indent=2,allow_nan=False))
if __name__=='__main__':main()
