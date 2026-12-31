"""Owner-local offline blinded review sheet for existing prepared current HUD samples."""
from pathlib import Path
import argparse,base64,hashlib,importlib.util,json,os,re
HERE=Path(__file__).resolve().parent
HARNESS=HERE.parent/'current-screenshot-diagnostic'
PINS={'diagnostic.py':'96e8635cb74f049dc4f9d1b8c91f8aedd47f7889d8bd7b2aaf9ead86dbb0403f',
      'PUBLIC-FILES.json':'2674f7c46454510e31bf55f98aa0b7ffd0dc6fb0fb9ea09c70b3ddb74ad5d882'}
MAX_EMBED_BYTES=48*1024*1024
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def helper():
    for n,h in PINS.items():
        p=HARNESS/n;need(p.is_file() and not p.is_symlink() and sha(p.read_bytes())==h,'existing HUD harness changed')
    spec=importlib.util.spec_from_file_location('pinned_current_review_harness',HARNESS/'diagnostic.py')
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def idcheck(r):
    need(type(r) is str and bool(re.fullmatch('[a-z0-9][a-z0-9_-]{0,63}',r)) and r!='replace','reviewer ID must be distinct lowercase local alias')
def private_dir(p):
    p=Path(p)
    if not p.exists():p.mkdir(mode=0o700)
    need(p.is_dir() and not p.is_symlink() and p.stat().st_mode&0o077==0,'owner-private output directory mode 0700 required')
    return p
def exclusive(p,b):
    with os.fdopen(os.open(p,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600),'wb') as f:f.write(b)
def serialize(d):
    return (json.dumps(d,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode()
def make(directory,sample_sha,reviewer,review_root):
    idcheck(reviewer);r=private_dir(review_root);h=helper()
    d,ims=h.load_samples(Path(directory),sample_sha)
    html_path=r/('reviewer-'+reviewer+'.html');session_path=r/('reviewer-'+reviewer+'-session.json')
    need(not html_path.exists() and not session_path.exists(),'reviewer session already allocated; no overwrites')
    total=0;frames=[]
    for row,im in zip(d['frames'],ims):
        p=h.safe(Path(directory),row['file']);b=p.read_bytes();total+=len(b)
        need(total<=MAX_EMBED_BYTES,'review sheet exceeds safe private size; shorten prepared batch')
        need(sha(b)==row['png_sha256'],'prepared PNG changed')
        frames.append(dict(occurrence_id=row['occurrence_id'],analysis_size=list(im.size),
             analysis_rgb_sha256=row['analysis_rgb_sha256'],png_sha256=row['png_sha256'],
             full_source_sha256=row['full_source_sha256'],full_source_rgb_sha256=row['full_source_rgb_sha256'],
             full_raster_size=row['full_raster_size'],player_viewport_xyxy=row['player_viewport_xyxy'],
             original_viewport_size=row['original_viewport_size'],clock=row['clock'],
             png='data:image/png;base64,'+base64.b64encode(b).decode('ascii')))
    payload=dict(schema='current_visual_manual_review_v1',sample_sha256=sample_sha,reviewer=reviewer,
                 route=d['route'],source_kind=d['source_kind'],source_manifest_sha256=d['source_manifest_sha256'],fields=list(h.FIELDS),statuses=list(h.STATUSES),frames=frames)
    raw=json.dumps(payload,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')
    t=(HERE/'template.html').read_text();script=(HERE/'contract.js').read_text()
    need(t.count('@@DATA@@')==t.count('@@CONTRACT@@')==1 and '</script' not in script.lower(),'review template changed')
    page=t.replace('@@DATA@@',raw).replace('@@CONTRACT@@',script).encode()
    exclusive(html_path,page)
    session=dict(schema='private_current_hud_sheet_session_v1',reviewer=reviewer,sample_sha256=sample_sha,
        html_sha256=sha(page),html_file=html_path.name,source_kind=d['source_kind'],route=d['route'],
        occurrences=len(frames),source_manifest_sha256=d['source_manifest_sha256'],review_task='private_current_hud_literal_geometry',split_scope='private_diagnostic_not_qualification',source_only_no_prediction_inputs=True)
    exclusive(session_path,serialize(session))
    return dict(session_sha256=sha(session_path.read_bytes()),occurrences=len(frames),private_sheet_created=True)
def typed_literal(field,literal):
    need(type(literal) is str and len(literal)<=24,'raw exact literal required')
    if field=='phase.round_raw':
        need(bool(re.fullmatch('[1-9]-[1-9]',literal)),'invalid exact round literal');return literal
    need(field in ('lobby.level','economy.gold') and bool(re.fullmatch('[0-9]{1,4}',literal)),'exact decimal digit literal required')
    v=int(literal)
    need(1<=v<=11 if field=='lobby.level' else 0<=v<=9999,'literal outside field domain')
    return v
def freeze(directory,sample_sha,reviewer,review_root,session_sha,draft):
    idcheck(reviewer);root=private_dir(review_root);h=helper()
    s=h.read(root/('reviewer-'+reviewer+'-session.json'),session_sha)
    need(set(s)=={'schema','reviewer','sample_sha256','html_sha256','html_file','source_kind','route','occurrences','source_manifest_sha256','review_task','split_scope','source_only_no_prediction_inputs'} and
        s['schema']=='private_current_hud_sheet_session_v1' and s['reviewer']==reviewer and s['sample_sha256']==sample_sha and s['source_only_no_prediction_inputs'] is True and s['html_file']=='reviewer-'+reviewer+'.html','session binding mismatch')
    p=root/s['html_file'];need(p.is_file() and not p.is_symlink() and p.stat().st_size<=MAX_EMBED_BYTES*2 and sha(p.read_bytes())==s['html_sha256'],'review sheet changed or missing')
    d,ims=h.load_samples(Path(directory),sample_sha);need(s['source_kind']==d['source_kind'] and s['route']==d['route'] and s['occurrences']==len(ims) and s['source_manifest_sha256']==d['source_manifest_sha256'] and s['review_task']=='private_current_hud_literal_geometry' and s['split_scope']=='private_diagnostic_not_qualification','prepared session changed')
    g=h.read(Path(draft))
    need(set(g)=={'schema','sample_sha256','reviewer','frames'} and g['schema']=='current_visual_manual_review_v1' and g['sample_sha256']==sample_sha and g['reviewer']==reviewer,'draft reviewer/sample mismatch')
    need(type(g['frames']) is list and len(g['frames'])==len(ims),'incomplete review')
    for row,ref,im in zip(d['frames'],g['frames'],ims):
        need(type(ref) is dict and set(ref)=={'occurrence_id','fields'} and row['occurrence_id']==ref['occurrence_id'] and set(ref['fields'])==set(h.FIELDS),'frame or field mismatch')
        for f,v in ref['fields'].items():
            need(type(v) is dict and set(v)=={'status','raw_literal','value','roi_xyxy','reason'},'unexpected review field key')
            status=v['status'];need(status in h.STATUSES and type(v['reason']) is str and bool(v['reason'].strip()) and len(v['reason'])<=300,'unreviewed field/reason')
            if status=='readable':
                exact=typed_literal(f,v['raw_literal']);need(type(exact) is type(v['value']) and exact==v['value'] and h.valid_box(v['roi_xyxy'],im.width,im.height),'raw literal/value/ROI disagree')
            else:need(v['raw_literal'] is None and v['value'] is None and v['roi_xyxy'] is None,'nonreadable fields cannot carry literal/value/ROI')
    # Preserve validated draft bytes in an exclusive private local receipt; existing freeze uses exact same material.
    kept=root/('reviewer-'+reviewer+'-review.json');out=root/('reviewer-'+reviewer+'-frozen.json')
    need(not kept.exists() and not out.exists(),'reviewer is already frozen or partially allocated')
    exclusive(kept,serialize(g));res=h.freeze(Path(directory),sample_sha,kept,out)
    # Existing scorer's validation remains authoritative; raw literal is an additional private field retained.
    h.validate_frozen(Path(directory),sample_sha,out,res['truth_sha256'])
    return res|{'reviewer':reviewer,'private_draft_sha256':sha(kept.read_bytes()),'qualifying_review':False}
def compare(directory,sample_sha,left,left_sha,right,right_sha,adjudicator,review_root):
    idcheck(adjudicator);h=helper();r=private_dir(review_root)
    d,_,a=h.validate_frozen(Path(directory),sample_sha,Path(left),left_sha)
    _,_,b=h.validate_frozen(Path(directory),sample_sha,Path(right),right_sha)
    for x in (a,b):idcheck(x['reviewer'])
    need(len({a['reviewer'],b['reviewer'],adjudicator})==3 and left_sha!=right_sha,'distinct reviewer/adjudicator aliases required')
    checks=[]
    for x,y in zip(a['frames'],b['frames']):
        rec={'occurrence_id':x['occurrence_id'],'fields':{}}
        for f in h.FIELDS:
            xx=x['fields'][f];yy=y['fields'][f]
            # Only this viewer's literal-aware frozen contract is comparable.
            need('raw_literal' in xx and 'raw_literal' in yy,'literal-aware independent reviews required')
            for z in (xx,yy):
                if z['status']=='readable':
                    v=typed_literal(f,z['raw_literal']);need(type(v) is type(z['value']) and v==z['value'],'frozen literal mismatch')
                else:need(z['raw_literal'] is None,'unexpected nonreadable literal')
            checks_here={k:xx.get(k)==yy.get(k) for k in ('status','raw_literal','value','roi_xyxy','roi_rgb_sha256')}
            rec['fields'][f]={'exact_agreement':all(checks_here.values()),'agreements':checks_here}
        checks.append(rec)
    report=dict(schema='private_current_hud_review_comparison_v1',sample_sha256=sample_sha,
                source_manifest_sha256=d['source_manifest_sha256'],adjudicator=adjudicator,
                left_reviewer=a['reviewer'],right_reviewer=b['reviewer'],left_truth_sha256=left_sha,right_truth_sha256=right_sha,
                review_task='private_current_hud_literal_geometry',split_scope='private_diagnostic_not_qualification',
                checks=checks,automatic_merge=False,actual_independence_verified=False)
    out=r/('adjudicator-'+adjudicator+'-comparison.json');exclusive(out,serialize(report))
    return dict(comparison_sha256=sha(out.read_bytes()),fields_compared=sum(len(x['fields']) for x in checks),
                exact_agreements=sum(v['exact_agreement'] for x in checks for v in x['fields'].values()),qualification=False)
if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);sub=ap.add_subparsers(dest='op',required=True)
    for op in ('make','freeze'):
        p=sub.add_parser(op);p.add_argument('--directory',type=Path,required=True);p.add_argument('--sample-sha',required=True);p.add_argument('--reviewer',required=True)
        p.add_argument('--review-root',type=Path,required=True)
        p.add_argument('--confirm-owner-local-private-review',action='store_true',required=True)
        if op=='freeze':p.add_argument('--session-sha',required=True);p.add_argument('--draft',type=Path,required=True)
    p=sub.add_parser('compare');p.add_argument('--directory',type=Path,required=True);p.add_argument('--sample-sha',required=True)
    for k in ('left','right'):p.add_argument('--'+k,type=Path,required=True);p.add_argument('--'+k+'-sha',required=True)
    p.add_argument('--adjudicator',required=True);p.add_argument('--review-root',type=Path,required=True)
    p.add_argument('--confirm-owner-local-private-review',action='store_true',required=True)
    args=vars(ap.parse_args());op=args.pop('op');args.pop('confirm_owner_local_private_review')
    print(json.dumps({'make':make,'freeze':freeze,'compare':compare}[op](**args),indent=2))
