"""Offline, local-only frozen HUD qualification runner. Two phases:
predict verifies source/model pins but never opens truth; score verifies
separate dual-review truth and emits only aggregate readiness. No download,
frame extraction, model training, or source identity/rights authentication.
Run only trusted, reviewer-approved local predictor code in an offline CPU
environment. This is not a sandbox for arbitrary Python.
"""
from __future__ import annotations
import argparse,collections,hashlib,importlib.util,importlib.machinery,importlib.metadata,json,math,os,platform,re,statistics,sys,time,random,types
from fractions import Fraction
from contextvars import ContextVar
from pathlib import Path
from PIL import Image
from evaluate_gate_v2 import FIELDS,FLAGS,STATES
from evaluate_gate_v22 import assess,SCHEMA,ROI_POLICY
# Exact immutable helper-only contract; do not overwrite separate QA code.
# Load the pinned source bytes directly rather than stale cached bytecode.
CONTRACT=Path(__file__).resolve().with_name('hud_benchmark_contract_v1.py')
CONTRACT_SHA256='f299f15c27b053c957e444ad6a954094828f053d56ea811423cc83f74cf1388e'
contract_bytes=CONTRACT.read_bytes()
if hashlib.sha256(contract_bytes).hexdigest()!=CONTRACT_SHA256:raise RuntimeError('immutable HUD helper contract SHA-256 mismatch')
contract=types.ModuleType('leopard_hud_benchmark_contract_v1')
exec(compile(contract_bytes,str(CONTRACT),'exec'),contract.__dict__)
valid_sha=contract.valid_sha;value_valid=contract.value_valid;roi_valid=contract.roi_valid;ensure=contract.ensure;exact_equal=contract.exact_equal
QUAL='real_heldout_native_authorized_recordings'
FIXTURE='generated_fixture_not_qualification'
FORBIDDEN_INPUT_HASHES=ContextVar('forbidden_local_input_hashes',default=frozenset())
HIDDEN_REASONS=('own_hud_absent','own_hud_hidden_by_choice','own_hud_hidden_while_scouting','own_hud_occluded','not_applicable_postgame','not_applicable_other_mode')
PRIOR_ROLES=('training','calibration','development','model_selection','previous_test_seen')
PRIOR_LINKS={'prior_source_sha_overlap':'source_sha256','prior_decoded_rgb_overlap':'decoded_rgb_sha256','prior_asset_overlap':'asset_sha256','prior_match_overlap':'match_id','prior_creator_player_overlap':'creator_player_group','prior_capture_session_overlap':'capture_session'}
def iou(a,b):
    x=max(0,min(a[2],b[2])-max(a[0],b[0]));y=max(0,min(a[3],b[3])-max(a[1],b[1]));n=x*y
    d=(a[2]-a[0])*(a[3]-a[1])+(b[2]-b[0])*(b[3]-b[1])-n
    return n/d if d else 0.
def binding(model_sha,code_sha,art_sha):
    return {'model_lock_sha256':model_sha,'code_manifest_sha256':code_sha,'model_manifest_sha256':art_sha}
def prior_ledger_checked(base,exposure,model_binding,frames,cache):
    ensure(all(exposure.get(k)==v for k,v in model_binding.items()),'exposure receipt exact model/code/artifact mismatch')
    ref=exposure['prior_exposure_ledger'];ledger=read(ref_checked(base,ref,cache))
    ensure(ledger.get('schema')==SCHEMA and all(ledger.get(k)==v for k,v in model_binding.items()) and ledger.get('complete_prior_exposure_reviewed') is True,'prior exposure ledger model binding/completeness mismatch')
    token(ledger,'reviewer_id');ref_checked(base,ledger['evidence_document'],cache)
    rows=ledger.get('source_records');ensure(isinstance(rows,list),'prior exposure source records missing')
    if not rows:ensure(ledger.get('reviewed_no_prior_source_records') is True,'empty prior exposure ledger requires explicit reviewed absence')
    ensure(type(ledger.get('unresolved_prior_source_count')) is int and ledger['unresolved_prior_source_count']>=0,'unresolved prior source count missing')
    ensure(type(exposure.get('unresolved_source_ancestry')) is int and exposure['unresolved_source_ancestry']>=ledger['unresolved_prior_source_count'],'exposure unresolved count conflicts with reviewed ledger')
    known={k:set() for k in PRIOR_LINKS.values()}
    for r in rows:
        ensure(r.get('role') in PRIOR_ROLES,'invalid prior source role')
        for k in ('source_sha256','decoded_rgb_sha256','asset_sha256'):ensure(valid_sha(r.get(k)),'invalid prior source/decoded/asset digest')
        for k in ('match_id','creator_player_group','capture_session'):token(r,k)
        for k in known:known[k].add(r[k])
    history_ref=ledger['model_source_history_review'];history=read(ref_checked(base,history_ref,cache))
    ensure(history.get('schema')==SCHEMA and all(history.get(k)==v for k,v in model_binding.items()) and history.get('source_records_sha256')==digest(rows),'model history review model/record binding mismatch')
    history_reviewer=token(history,'reviewer_id')
    ensure(history.get('independently_reviewed_model_source_history') is True and history_reviewer not in (ledger['reviewer_id'],exposure['reviewer_id']),'model history review not independently attested')
    role_table=history.get('history_by_role');ensure(isinstance(role_table,dict) and set(role_table)==set(PRIOR_ROLES),'incomplete model history review roles')
    counts=collections.Counter(r['role'] for r in rows);unknown=0
    for role in PRIOR_ROLES:
        q=role_table[role];ensure(q.get('reviewed_complete') is True and type(q.get('reviewed_source_records')) is int and q['reviewed_source_records']==counts[role] and type(q.get('unresolved_source_records')) is int and q['unresolved_source_records']>=0,'model history reviewed role count mismatch')
        unknown+=q['unresolved_source_records'];ref_checked(base,q['role_evidence_document'],cache)
    ensure(unknown==ledger['unresolved_prior_source_count'],'model history unknown count mismatch')
    zero_proven=not rows and unknown==0 and history.get('zero_real_source_history_proven') is True and history.get('model_origin_scope') in ('synthetic_only_independently_verified','data_free_independently_verified')
    if not rows:
        ensure(zero_proven,'empty prior source history not independently proven')
        ref_checked(base,history['zero_source_history_evidence'],cache)
    history_info={'model_source_history_review_sha256':history_ref['sha256'],'reviewed_prior_source_records':len(rows),'unresolved_prior_source_records':unknown,'prior_zero_history_proven':zero_proven}
    current={k:set() for k in known}
    for r in frames:
        current['source_sha256'].add(r['raster']['sha256'])
        for k in current:
            if k!='source_sha256':current[k].add(r[k])
    actual={metric:len(known[k]&current[k]) for metric,k in PRIOR_LINKS.items()}
    for k,v in actual.items():ensure(type(exposure.get(k)) is int and exposure[k]==v,'exposure receipt computed prior overlap mismatch: '+k)
    return actual,ref['sha256'],history_info

def sha(p):
    h=hashlib.sha256()
    with Path(p).open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()
def digest(v):return hashlib.sha256(json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def read(p):
    def unique(pairs):
        out={}
        for k,v in pairs:
            ensure(k not in out,'duplicate JSON object member: '+k);out[k]=v
        return out
    def invalid_constant(s):raise ValueError('non-finite JSON constant: '+s)
    return json.loads(Path(p).read_text(),object_pairs_hook=unique,parse_constant=invalid_constant)
def inventory_digest(doc):
    # Noncircular inventory receipt: both independently reviewed selection
    # and exposure attestations pin scope + exact rights file + every complete
    # source frame record, including rational timestamp and private grouping.
    return digest({'source_scope':doc['source_scope'],'rights_ledger':doc['rights_ledger'],'frames':doc['frames']})
def receipt_key(r):
    return {k:r[k] for k in ('raster','decoded_rgb_sha256','native_size','asset_sha256','pts','time_base')}
def ref_checked(base,r,cache=None):
    ensure(isinstance(r,dict) and set(r)=={'file','sha256'} and isinstance(r['file'],str) and valid_sha(r['sha256']),'strict local file reference required')
    ensure(r['sha256'] not in FORBIDDEN_INPUT_HASHES.get(),'frozen truth digest may not be a prediction input reference')
    rel=Path(r['file']);ensure(not rel.is_absolute() and '..' not in rel.parts,'absolute/traversal path forbidden')
    p=(base/rel).resolve();ensure(base in p.parents and p.is_file(),'outside authorized local root or missing file')
    key=(p,r['sha256'])
    if cache is None or key not in cache:
        ensure(sha(p)==r['sha256'],'exact file SHA-256 mismatch')
        if cache is not None:cache.add(key)
    return p
def pinned(base,name,h):
    ensure(valid_sha(h),'invalid explicit SHA pin');p=Path(name)
    if p.is_absolute():
        try:p=p.resolve().relative_to(base)
        except ValueError:raise ValueError('manifest outside authorized local root')
    return ref_checked(base,{'file':str(p),'sha256':h})
def token(q,k):ensure(isinstance(q.get(k),str) and bool(q[k].strip()),'missing explicit '+k);return q[k]
def verify_manifest(base,path,expected,model_binding):
    p=pinned(base,path,expected);doc=read(p);ensure(isinstance(doc,dict) and doc.get('schema')==SCHEMA,'unsupported source manifest schema')
    ensure(doc.get('source_scope') in (QUAL,FIXTURE),'unsupported source scope; public static previews not accepted as recordings')
    refs={};cache=set();seen_pts=set();rgb_seen=set();identities={};assets={};rights_ref=doc['rights_ledger'];rights=read(ref_checked(base,rights_ref,cache));ensure(rights.get('schema')==SCHEMA and isinstance(rights.get('assets'),list),'invalid rights ledger')
    for r in rights['assets']:
        a=r['asset'];f=ref_checked(base,a,cache);h=a['sha256'];ensure(h not in assets,'duplicate source recording')
        ensure(r.get('kind')==('generated_fixture_sequence' if doc['source_scope']==FIXTURE else 'authorized_local_recording'),'unapproved asset kind')
        ensure(r.get('private_evaluation_permitted') is True and r.get('reviewed_permission') is True,'private evaluation rights not reviewed/authorized')
        permission=read(ref_checked(base,r['permission_evidence'],cache))
        ensure(permission.get('schema')==SCHEMA and permission.get('asset_sha256')==h and permission.get('private_evaluation_permitted') is True and permission.get('reviewed_permission') is True,'permission receipt not bound to exact recording');token(permission,'reviewer_id')
        # Either local consent/document bytes or an explicit generated test
        # placeholder; reviewer interpretation is not independently authenticated.
        ref_checked(base,permission['evidence_document'],cache)
        ancestry=read(ref_checked(base,r['asset_ancestry_evidence'],cache))
        ensure(ancestry.get('schema')==SCHEMA and ancestry.get('asset_sha256')==h and ancestry.get('ancestry_verified') is True,'asset ancestry receipt not bound to recording')
        token(ancestry,'reviewer_id');ref_checked(base,ancestry['evidence_document'],cache)
        group,session=token(ancestry,'creator_player_group'),token(ancestry,'capture_session')
        ensure(r.get('creator_player_group')==group and r.get('capture_session')==session,'rights ledger asset ancestry mismatch')
        assets[h]=(f,group,session)
    selection=read(ref_checked(base,doc['selection_plan'],cache));exposure=read(ref_checked(base,doc['split_exposure_audit'],cache))
    ensure(selection.get('schema')==SCHEMA and selection.get('locked_before_predictions') is True,'selection not frozen')
    ensure(exposure.get('schema')==SCHEMA and exposure.get('reviewer_verified') is True,'exposure audit not reviewer verified')
    ensure(isinstance(doc.get('frames'),list) and len(doc['frames'])>0,'no local frames')
    inventory=inventory_digest(doc)
    ensure(selection.get('source_inventory_sha256')==inventory and exposure.get('source_inventory_sha256')==inventory,'selection/exposure receipt inventory mismatch')
    token(selection,'reviewer_id');token(exposure,'reviewer_id')
    ensure(selection.get('roi_support_policy')==ROI_POLICY,'required exact dual-review ROI policy not pre-frozen')
    overlaps,ledger_sha,history_info=prior_ledger_checked(base,exposure,model_binding,doc['frames'],cache)
    if doc['source_scope']==QUAL:
        ensure(not any(overlaps.values()),'actual heldout source overlaps exact model-bound prior exposure: do not infer')
        ensure(exposure.get('unresolved_source_ancestry')==0 and type(exposure.get('near_duplicate_or_time_neighbor_leaks')) is int and exposure['near_duplicate_or_time_neighbor_leaks']==0,'unresolved ancestry or near/time-neighbor overlap; do not infer actual heldout')
        ensure(all(exposure.get(k) is True for k in ('match_identity_verified','creator_player_session_ancestry_verified','all_prior_training_calibration_development_exposure_audited','exact_and_near_duplicate_screening_verified')),'actual holdout ancestry/exposure screening not independently reviewed')
    for r in doc['frames']:
        h=r['raster']['sha256'];ensure(h not in refs,'duplicate exact frame bytes');f=ref_checked(base,r['raster'],cache);asset=r['asset_sha256'];ensure(asset in assets,'source recording absent from authorized rights ledger')
        wh=r.get('native_size');ensure(isinstance(wh,list) and len(wh)==2 and all(type(x)is int and x>0 for x in wh),'invalid native dimensions')
        t=r.get('pts');tb=r.get('time_base')
        ensure(type(t)is int and isinstance(tb,list) and len(tb)==2 and all(type(x)is int and x>0 for x in tb),'explicit integer PTS/rational time base required')
        ensure(r.get('native_dimensions_verified') is True and r.get('source_frame_pts_verified') is True,'unverified source dimensions/PTS')
        timestamp=(asset,Fraction(t*tb[0],tb[1]));ensure(timestamp not in seen_pts,'duplicate recording timestamp');seen_pts.add(timestamp)
        # Exact local frame extraction/timestamp evidence reviewed elsewhere.
        # Never infer PTS from filenames, upload time or image index.
        timestamp_receipt=read(ref_checked(base,r['timestamp_evidence'],cache))
        ensure(timestamp_receipt.get('schema')==SCHEMA and timestamp_receipt.get('source_frame')==receipt_key(r) and timestamp_receipt.get('native_dimensions_verified') is True and timestamp_receipt.get('source_frame_pts_verified') is True,'timestamp receipt not bound to exact frame/asset/rational PTS');token(timestamp_receipt,'reviewer_id')
        ref_checked(base,timestamp_receipt['evidence_document'],cache)
        for k in ('match_id','creator_player_group','capture_session','patch','layout','primary_scene'):token(r,k)
        ensure(r['primary_scene'] in STATES,'unsupported primary scene stratum')
        ancestry=(r['creator_player_group'],r['capture_session']);ensure(ancestry==assets[asset][1:],'same recording has inconsistent reviewed creator/session ancestry')
        ensure(r['match_id'] not in identities or identities[r['match_id']]==ancestry,'same match has inconsistent creator/session group');identities[r['match_id']]=ancestry
        with Image.open(f) as image:
            ensure(list(image.size)==wh and getattr(image,'n_frames',1)==1,'source raster dimensions/animation mismatch')
            rgb=image.convert('RGB');rh=hashlib.sha256(rgb.tobytes()).hexdigest()
        ensure(valid_sha(r.get('decoded_rgb_sha256')) and r['decoded_rgb_sha256']==rh and rh not in rgb_seen,'decoded RGB identity mismatch/duplicate frame');rgb_seen.add(rh)
        refs[h]=(f,r)
    ensure(set(selection.get('ordered_source_sha256',[]))==set(refs) and len(selection['ordered_source_sha256'])==len(refs) and list(refs)==selection['ordered_source_sha256'],'source selection/order mismatch')
    return doc,refs,selection,exposure,overlaps,ledger_sha,history_info
def model_checked(base,path,expected):
    p=pinned(base,path,expected);d=read(p)
    ensure(d.get('schema')==SCHEMA and d.get('frozen_before_predictions') is True and d.get('trusted_local_offline_entrypoint') is True and d.get('reviewed_dependency_pins') is True,'model lock not reviewed/frozen/local')
    code=d.get('code_files');art=d.get('artifact_files')
    ensure(isinstance(code,list) and code and isinstance(art,list) and art,'pinned code and model artifact manifests required')
    allrefs=code+art;paths=[ref_checked(base,r) for r in allrefs];ensure(len(set(paths))==len(paths),'duplicate model file path')
    e=ref_checked(base,d['entrypoint']);ensure(d['entrypoint'] in code and e.suffix=='.py','entrypoint must be in pinned Python code manifest')
    for k in ('predict_function','configure_function'):
        q=d.get(k);ensure((k=='configure_function' and q is None) or isinstance(q,str) and re.fullmatch('[A-Za-z_][A-Za-z_0-9]*',q),'invalid explicit model function name')
    runtime=d.get('runtime_versions')
    ensure(isinstance(runtime,dict) and runtime.get('python')==platform.python_version() and isinstance(runtime.get('packages'),dict),'runtime Python version pin mismatch/missing')
    ensure('Pillow' in runtime['packages'],'source RGB decoder package version pin required')
    for package,wanted in runtime['packages'].items():
        ensure(isinstance(package,str) and package and isinstance(wanted,str) and wanted,'invalid runtime package version pin')
        try:observed=importlib.metadata.version(package)
        except importlib.metadata.PackageNotFoundError:raise ValueError('missing pinned runtime package: '+package)
        ensure(observed==wanted,'runtime package version mismatch: '+package)
    return d,e,digest(code),digest(art)
def write_private(base,path,obj):
    raw=Path(path);p=raw if raw.is_absolute() else Path.cwd()/raw
    ensure('..' not in p.parts and base in p.parents and p.parent.is_dir(),'output must remain within authorized local root')
    ensure(not p.is_symlink() and all(not q.is_symlink() for q in p.parents if base in q.parents),'output symlink path forbidden')
    ensure(p==p.resolve(),'output path resolves differently from explicit location')
    data=(json.dumps(obj,indent=2,allow_nan=False)+'\n').encode()
    fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL|getattr(os,'O_NOFOLLOW',0),0o600)
    with os.fdopen(fd,'wb') as f:f.write(data);f.flush();os.fsync(f.fileno())
    return sha(p)
def result_signature(d,wh):
    ensure(isinstance(d,dict) and 'game_state' in d and d['game_state'] is None,'model attempted promoted state or malformed result')
    ensure(d.get('status') in ('research_candidate_only','unsupported_viewport'),'invalid model response status')
    fs=d.get('fields');ensure(isinstance(fs,dict) and set(fs)==set(FIELDS),'missing or extra core field')
    out={}
    for f,q in fs.items():
        ensure(isinstance(q,dict) and 'value' in q and 'roi' in q and q.get('accepted_game_state') is None,'missing field evidence or state promotion');v=q['value'];b=q['roi'];ensure(value_valid(f,v),'invalid typed core field value');ensure(d['status']=='research_candidate_only' or v is None,'unsupported viewport emitted a field')
        ensure((v is None and b is None) or (v is not None and roi_valid(b,*wh)),'value/ROI source support inconsistency')
        a=q.get('attempts');ensure(isinstance(a,list),'missing complete field attempt list')
        reason=q.get('reason');visibility_reason=q.get('visibility_reason')
        ensure(reason is None or isinstance(reason,str),'invalid optional raw abstention reason')
        ensure(visibility_reason is None or visibility_reason in HIDDEN_REASONS,'invalid typed visibility reason')
        ensure(v is None or visibility_reason is None,'positive field cannot assert hidden visibility')
        out[f]={'value':v,'roi':b,'attempt_count':len(a),'model_status':d['status'],'raw_reason':reason,'visibility_reason':visibility_reason}
    return out
def cpu_model():
    try:
        for l in Path('/proc/cpuinfo').read_text().splitlines():
            if l.startswith('model name'):return l.split(':',1)[1].strip()
    except OSError:pass
    return platform.processor() or platform.machine()
class PinnedSourceLoader(importlib.machinery.SourceFileLoader):
    # Do not trust an old timestamp-based pyc for reviewed source.
    def __init__(self,fullname,path,expected):
        super().__init__(fullname,str(path));self.expected=expected
    def get_code(self,fullname):
        raw=Path(self.path).read_bytes();ensure(hashlib.sha256(raw).hexdigest()==self.expected,'local model source changed during import')
        return self.source_to_code(raw,self.path)
class PinnedLocalFinder:
    def __init__(self,base,files):self.base=base;self.files=files
    def find_spec(self,fullname,path=None,target=None):
        spec=importlib.machinery.PathFinder.find_spec(fullname,path,target)
        if spec is None or spec.origin is None:return None
        p=Path(spec.origin).resolve()
        if self.base not in p.parents:return None
        ensure(p.suffix=='.py' and p in self.files,'unpinned local dependency (or local non-source loader): '+str(p.name))
        spec.loader=PinnedSourceLoader(fullname,p,self.files[p]);return spec

def predict_phase(base,source_manifest,source_sha,model_manifest,model_sha,truth_sha,rater1_sha,rater2_sha,repeat,threads,out):
    truth_pins=(truth_sha,rater1_sha,rater2_sha)
    ensure(all(valid_sha(h) for h in truth_pins) and len(set(truth_pins))==3,'three distinct pre-frozen truth/rater digests required without truth files')
    state=FORBIDDEN_INPUT_HASHES.set(frozenset(truth_pins))
    try:return _predict_phase(base,source_manifest,source_sha,model_manifest,model_sha,truth_sha,rater1_sha,rater2_sha,repeat,threads,out)
    finally:FORBIDDEN_INPUT_HASHES.reset(state)

def _predict_phase(base,source_manifest,source_sha,model_manifest,model_sha,truth_sha,rater1_sha,rater2_sha,repeat,threads,out):
    ensure(type(repeat)is int and repeat>0 and type(threads)is int and threads>0,'positive repeat and threads required')
    lock,entry,code_sha,art_sha=model_checked(base,model_manifest,model_sha);model_binding=binding(model_sha,code_sha,art_sha)
    doc,refs,_,_,_,ledger_sha,history_info=verify_manifest(base,source_manifest,source_sha,model_binding)
    for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[k]=str(threads)
    # Trusted code only. No network operations performed by this runner;
    # use an offline worker since imported code is not sandboxed here.
    code_pins={ref_checked(base,r):r['sha256'] for r in lock['code_files']}
    ensure(all(p.suffix=='.py' for p in code_pins),'code_files must contain Python source; put config/data/binary assets under artifact_files')
    existing_modules=set(sys.modules)
    for k,m in tuple(sys.modules.items()):
        f=getattr(m,'__file__',None)
        if f and Path(f).resolve() in code_pins:raise ValueError('pinned model dependency already imported before frozen worker: '+k)
    finder=PinnedLocalFinder(base,code_pins);sys.meta_path.insert(0,finder);old_sys_path=list(sys.path)
    try:
        start=time.perf_counter_ns();sys.path.insert(0,str(entry.parent));loader=PinnedSourceLoader('leopard_explicit_frozen_predictor',entry,lock['entrypoint']['sha256']);s=importlib.util.spec_from_file_location('leopard_explicit_frozen_predictor',entry,loader=loader);mod=importlib.util.module_from_spec(s);sys.modules[s.name]=mod;loader.exec_module(mod)
        if lock['configure_function'] is not None:getattr(mod,lock['configure_function'])()
        fn=getattr(mod,lock['predict_function']);pred={};timed=[]
        def load(h):
            p,r=refs[h]
            with Image.open(p) as im:a=im.convert('RGB')
            ensure(list(a.size)==r['native_size'] and hashlib.sha256(a.tobytes()).hexdigest()==r['decoded_rgb_sha256'],'source changed before timed call')
            return a,r
        first=next(iter(refs));im,r=load(first);warm=result_signature(fn(im),r['native_size']);cold=(time.perf_counter_ns()-start)/1e6
        for cycle in range(repeat):
            # Same exact count of timed iterations per source; reverse alternating
            # order to minimize deterministic first/last scene bias.
            for h in (list(refs)[::-1] if cycle%2 else refs):
                im,r=load(h);t=time.perf_counter_ns();z=fn(im);ms=(time.perf_counter_ns()-t)/1e6;sig=result_signature(z,r['native_size'])
                ensure(h not in pred or pred[h]==sig,'frozen result non-deterministic across balanced repeats')
                if h==first:ensure(sig==warm,'cold and warm output inconsistent')
                pred[h]=sig;timed.append({'source_sha256':h,'repeat':cycle,'latency_ms':ms})
    finally:
        if finder in sys.meta_path:sys.meta_path.remove(finder)
        sys.path[:]=old_sys_path
        for k in set(sys.modules)-existing_modules:
            f=getattr(sys.modules[k],'__file__',None)
            if f and (base in Path(f).resolve().parents):sys.modules.pop(k,None)
    # Explicit postflight byte integrity; no truth file ever opened.
    verify_manifest(base,source_manifest,source_sha,model_binding);model_checked(base,model_manifest,model_sha)
    payload=dict(schema=SCHEMA,source_scope=doc['source_scope'],source_manifest_sha256=source_sha,model_lock_sha256=model_sha,code_manifest_sha256=code_sha,model_manifest_sha256=art_sha,truth_manifest_sha256=truth_sha,rater1_sha256=rater1_sha,rater2_sha256=rater2_sha,prior_exposure_ledger_sha256=ledger_sha,model_source_history_review_sha256=history_info['model_source_history_review_sha256'],source_count=len(refs),predictions=pred,timing_trace=timed,timing_trace_sha256=digest(timed),repeat=repeat,requested_cpu_threads=threads,cpu_model=cpu_model(),cold_start_ms=cold,raw_media_exported=False,truth_opened=False,scope_warning='Requested CPU threads and elapsed wall-clock are measured here; actual model thread/device/trace provenance still requires reviewer verification for qualification. Pinned local Python sources loaded directly; external packages checked by version, not binary proof.')
    return write_private(base,out,payload)
def field_table(doc,refs,source_sha,consensus=False):
    ensure(doc.get('schema')==SCHEMA and doc.get('source_manifest_sha256')==source_sha and doc.get('reviewed_before_predictions') is True,'review scope or freeze mismatch');token(doc,'reviewer_id');rows={}
    for r in doc.get('rows',[]):
        h,f=r.get('source_sha256'),r.get('field');ensure(h in refs and f in FIELDS and (h,f) not in rows,'invalid/duplicate source field review')
        v=r.get('value');st=r.get('status');b=r.get('bbox');reason=r.get('hidden_reason');hrs=r.get('hidden_reason_status')
        ensure(st in ('readable','hidden','unknown') and value_valid(f,v),'bad reference status/value')
        if st=='readable':
            ensure(v is not None and reason is None and hrs=='not_applicable','readable reference value/reason contradiction')
            if consensus:ensure((r.get('roi_status')=='reviewed' and roi_valid(b,*refs[h][1]['native_size'])) or (r.get('roi_status')=='unresolved' and b is None),'invalid consensus ROI status')
            else:ensure(roi_valid(b,*refs[h][1]['native_size']),'reviewed readable ROI required')
        else:
            ensure(v is None and b is None,'non-readable reference value/ROI contradiction')
            ensure((st=='hidden' and ((hrs=='reviewed' and reason in HIDDEN_REASONS) or (hrs=='unresolved' and reason is None))) or (st=='unknown' and reason is None and hrs=='not_applicable'),'hidden reason missing or unknown reason contradiction')
            if consensus:ensure(r.get('roi_status')=='not_applicable','non-readable consensus ROI status invalid')
        rows[h,f]={'status':st,'value':v,'bbox':b,'hidden_reason':reason,'hidden_reason_status':hrs,'roi_status':r.get('roi_status')}
    ensure(set(rows)=={(h,f) for h in refs for f in FIELDS},'review denominator not complete')
    return rows
def check_consensus(a,b,c):
    for k,q in c.items():
        x,y=a[k],b[k];key=lambda z:(z['status'],z['value'])
        if key(x)!=key(y):
            ensure(key(q)==('unknown',None) and q['roi_status']=='not_applicable','disagreement requires explicit unknown; no silent adjudication');continue
        ensure(key(q)==key(x),'consensus differs from independent agreement')
        if q['status']=='hidden':
            # A reason disagreement does not erase actual hidden visibility.
            # Preserve the hidden opportunity; reason remains unverified.
            same=x['hidden_reason_status']==y['hidden_reason_status']=='reviewed' and x['hidden_reason']==y['hidden_reason']
            ensure((same and q['hidden_reason_status']=='reviewed' and q['hidden_reason']==x['hidden_reason']) or (not same and q['hidden_reason_status']=='unresolved' and q['hidden_reason'] is None),'hidden reason disagreement/consensus mismatch')
        if q['status']=='readable':
            agree=iou(x['bbox'],y['bbox'])>=ROI_POLICY['reviewer_agreement_min_iou']
            if not agree:ensure(q['roi_status']=='unresolved','disagreeing reviewed ROI cannot be promoted')
            elif q['roi_status']=='reviewed':
                ensure(min(iou(q['bbox'],x['bbox']),iou(q['bbox'],y['bbox']))>=ROI_POLICY['consensus_support_min_iou'],'consensus ROI not supported by both reviewers')
def roi_supported(pred,a,b,c):
    return c['roi_status']=='reviewed' and min(iou(pred,a['bbox']),iou(pred,b['bbox']),iou(pred,c['bbox']))>=ROI_POLICY['prediction_support_min_iou']
def grouped_uncertainty(groups):
    values=[(q['correct'],q['readable']) for q in groups.values() if q['readable']]
    if len(values)<2:return {'groups_with_readable':len(values),'interval':None,'method':'not estimable from fewer than two readable match groups'}
    rng=random.Random(20261230);samples=[]
    for _ in range(2000):
        z=rng.choices(values,k=len(values));samples.append(sum(v[0] for v in z)/sum(v[1] for v in z))
    samples.sort()
    return {'groups_with_readable':len(values),'interval':[samples[math.ceil(.025*len(samples))-1],samples[math.ceil(.975*len(samples))-1]],'method':'descriptive match-cluster percentile bootstrap, 2000 resamples seed 20261230; not a gate confidence criterion'}
def histogram(values):return {str(k):v for k,v in sorted(collections.Counter(values).items())}
def score_phase(base,source_manifest,source_sha,model_manifest,model_sha,truth_manifest,truth_sha,prediction,pred_sha,output,timing_review=None,timing_review_sha=None):
    lock,_,code_sha,art_sha=model_checked(base,model_manifest,model_sha);model_binding=binding(model_sha,code_sha,art_sha);doc,refs,selection,exp,overlaps,ledger_sha,history_info=verify_manifest(base,source_manifest,source_sha,model_binding)
    truth=read(pinned(base,truth_manifest,truth_sha));p=read(pinned(base,prediction,pred_sha))
    ensure(p.get('schema')==SCHEMA and p.get('source_scope')==doc['source_scope'] and p.get('source_manifest_sha256')==source_sha and p.get('model_lock_sha256')==model_sha and p.get('code_manifest_sha256')==code_sha and p.get('model_manifest_sha256')==art_sha and p.get('truth_manifest_sha256')==truth_sha and p.get('prior_exposure_ledger_sha256')==ledger_sha and p.get('model_source_history_review_sha256')==history_info['model_source_history_review_sha256'] and p.get('truth_opened') is False and p.get('raw_media_exported') is False,'prediction bundle pins/scope mismatch')
    ensure(p.get('rater1_sha256')==truth['rater1']['sha256'] and p.get('rater2_sha256')==truth['rater2']['sha256'] and len({truth_sha,p.get('rater1_sha256'),p.get('rater2_sha256')})==3,'pre-frozen independent rater digest mismatch')
    r1=read(ref_checked(base,truth['rater1']));r2=read(ref_checked(base,truth['rater2']));ensure(r1.get('reviewer_id')!=r2.get('reviewer_id') and truth['rater1']['sha256']!=truth['rater2']['sha256'],'independent distinct reviewers required')
    a=field_table(r1,refs,source_sha);b=field_table(r2,refs,source_sha);c=field_table(truth,refs,source_sha,True);check_consensus(a,b,c)
    pred=p['predictions'];ensure(set(pred)==set(refs) and p['source_count']==len(refs),'prediction source denominator mismatch')
    by={f:collections.Counter({k:0 for k in ('readable','correct','wrong','abstain_readable','hidden','hidden_withheld','hidden_emitted','unknown','unknown_withheld','unknown_emitted')}) for f in FIELDS};frame=collections.Counter();attempts=collections.Counter();value_only=collections.Counter();roi_outcomes=collections.Counter();hidden_reasons=collections.Counter();scene=collections.defaultdict(collections.Counter);groups=collections.defaultdict(collections.Counter);evidence_frames=collections.Counter()
    for h,z in pred.items():
        ensure(isinstance(z,dict) and set(z)==set(FIELDS),'prediction core field denominator mismatch');ensure(len({q.get('model_status') for q in z.values()})==1,'inconsistent per-frame model status');labels=[];unverified_hidden=False
        for f,q in z.items():
            v=q['value'];ensure(value_valid(f,v) and ((v is None and q['roi'] is None) or (v is not None and roi_valid(q['roi'],*refs[h][1]['native_size']))),'malformed prediction value/ROI')
            ensure(q.get('model_status') in ('research_candidate_only','unsupported_viewport') and (q['model_status']=='research_candidate_only' or v is None),'invalid recorded model status')
            ensure('raw_reason' in q and (q['raw_reason'] is None or isinstance(q['raw_reason'],str)) and 'visibility_reason' in q and (q['visibility_reason'] is None or q['visibility_reason'] in HIDDEN_REASONS) and (v is None or q['visibility_reason'] is None),'invalid recorded reason')
            n=q.get('attempt_count');ensure(type(n)is int and n>=0,'malformed field attempt count');attempts[f]+=n
            gt=c[h,f];st=gt['status'];by[f][st]+=1;sc=scene[refs[h][1]['primary_scene']];g=groups[refs[h][1]['match_id']];sc[st]+=1
            if st=='readable':
                g['readable']+=1;value_only['readable']+=1
                if gt['roi_status']=='unresolved':roi_outcomes['readable_roi_unresolved']+=1
                elif v is not None and roi_supported(q['roi'],a[h,f],b[h,f],gt):roi_outcomes['emitted_roi_supported']+=1
                elif v is not None:roi_outcomes['emitted_roi_unsupported']+=1
                if v is None:o='abstain_readable';value_only['abstain_readable']+=1
                elif not exact_equal(v,gt['value']):o='wrong';value_only['wrong']+=1
                else:
                    value_only['correct']+=1
                    if roi_supported(q['roi'],a[h,f],b[h,f],gt):o='correct';g['correct']+=1
                    else:o='wrong';roi_outcomes['value_only_correct_roi_unsupported']+=1
            else:
                o=st+('_withheld' if v is None else '_emitted')
                if st=='hidden' and v is None:
                    supported=gt['hidden_reason_status']=='reviewed' and q['model_status']=='research_candidate_only' and q['visibility_reason']==gt['hidden_reason']
                    hidden_reasons['verified_hidden_reason' if supported else 'unverified_hidden_reason']+=1;sc['verified_hidden_reason' if supported else 'unverified_hidden_reason']+=1;unverified_hidden=unverified_hidden or not supported
            by[f][o]+=1;sc[o]+=1;labels.append((st,o))
        label='contains_unknown_reference' if any(s=='unknown' for s,o in labels) else 'any_scored_core_miss' if any(o in ('wrong','abstain_readable','hidden_emitted') for s,o in labels) else 'all_scored_core_correct'
        frame[label]+=1;evidence_frames['all_evidence_supported' if label=='all_scored_core_correct' and not unverified_hidden else 'contains_unknown_reference' if label=='contains_unknown_reference' else 'any_evidence_miss']+=1
    trace=p['timing_trace'];ensure(digest(trace)==p['timing_trace_sha256'],'timing trace checksum mismatch')
    repeat=p.get('repeat');ensure(type(repeat)is int and repeat>0,'invalid repeat')
    seen=set();times=[];timed=collections.Counter()
    for row in trace:
        h,k,t=row['source_sha256'],row['repeat'],row['latency_ms'];ensure(h in refs and type(k)is int and 0<=k<repeat and (h,k) not in seen and type(t) in (int,float) and math.isfinite(t) and t>=0,'invalid timing event')
        seen.add((h,k));timed[h]+=1;times.append(t)
    ensure(seen=={(h,k) for h in refs for k in range(repeat)},'balanced full-frame timing denominator mismatch');s=sorted(times)
    matches=collections.Counter(r['match_id'] for _,r in refs.values());creators=collections.Counter(r['creator_player_group'] for _,r in refs.values());strata=collections.Counter(r['primary_scene'] for _,r in refs.values())
    # Evidence flags are independent reviewer attestations frozen in source
    # scope/selection/exposure documents, not deduced from row counts.
    flags={k:(exp.get(k) is True and doc['source_scope']==QUAL) for k in FLAGS};flags.update({k:selection.get(k) is True and doc['source_scope']==QUAL for k in ('source_selection_and_metric_frozen_before_predictions','representative_visibility_strata_verified')});flags['dual_independent_truth_frozen_before_predictions']=doc['source_scope']==QUAL and truth.get('reviewed_before_predictions') is True;flags['reviewer_disagreements_adjudicated_or_unknown']=doc['source_scope']==QUAL
    # Timing review requires a separate offline verification of device/thread
    # configuration and full attempted field preprocessing; raw provenance
    # is not self-certified. Source preflight flags cannot assert those.
    flags['full_frame_scene_layout_ocr_fusion_timed']=False
    report=flags|{'source_scope':doc['source_scope'],'source_manifest_sha256':source_sha,'model_manifest_sha256':art_sha,'code_manifest_sha256':code_sha,'truth_manifest_sha256':truth_sha,'source_rights_ledger_sha256':doc['rights_ledger']['sha256'],'split_exposure_audit_sha256':doc['split_exposure_audit']['sha256'],'selection_plan_sha256':doc['selection_plan']['sha256'],'timing_trace_sha256':p['timing_trace_sha256'],'distinct_source_frames':len(refs),'distinct_verified_matches':len(matches) if exp.get('match_identity_verified') is True else 0,'distinct_verified_creator_player_groups':len(creators) if exp.get('creator_player_session_ancestry_verified') is True else 0,'match_frame_count_histogram':histogram(matches.values()),'creator_player_frame_count_histogram':histogram(creators.values()),'group_concentration_audit_verified':exp.get('group_concentration_audit_verified') is True and doc['source_scope']==QUAL,'scene_strata_distinct_frames':{k:strata[k] for k in STATES},'by_field':{f:dict(n) for f,n in by.items()},'frame_outcomes':{k:frame[k] for k in ('all_scored_core_correct','any_scored_core_miss','contains_unknown_reference')},'static_preview_frames':0,'synthetic_or_development_frames':len(refs) if doc['source_scope']==FIXTURE else 0,'warm_full_frame_timing':dict(distinct_timed_source_frames=len(timed),calls=len(times),cpu_threads=p['requested_cpu_threads'],cpu_model=p['cpu_model'],p50_ms=statistics.median(times),p95_ms=s[math.ceil(.95*len(s))-1],max_ms=s[-1],cold_start_ms=p['cold_start_ms'],device='cpu',p95_method='nearest_rank',includes_all_attempted_fields=False,decoded_rgb_to_structured_result=True,timing_trace_same_model_scope_verified=False,balanced_timing_trace_verified=False,calls_per_source_frame_histogram=histogram(timed.values())),'attempt_count_first_prediction':dict(attempts)}
    for k in ('exact_duplicate_source_frames','near_duplicate_or_time_neighbor_leaks','prior_match_overlap','prior_creator_player_overlap','prior_capture_session_overlap','unresolved_source_ancestry','unresolved_patch_or_layout','missing_native_dimensions','missing_or_unverified_pts','unverified_rights_frames'):
        if k in exp:report[k]=exp[k]
    report.update(source_bound_evidence_schema=SCHEMA,model_lock_sha256=model_sha,prior_exposure_ledger_sha256=ledger_sha,rater1_sha256=p['rater1_sha256'],rater2_sha256=p['rater2_sha256'],model_bound_prior_exposure_receipt_verified=doc['source_scope']==QUAL,asset_ancestry_receipts_verified=doc['source_scope']==QUAL,dual_review_roi_support_policy_frozen=doc['source_scope']==QUAL,hidden_reason_reviewed_or_unresolved=doc['source_scope']==QUAL,three_truth_digests_isolated_independently_verified=False)
    report.update(overlaps);report.update(history_info);report['model_source_history_independently_reviewed']=doc['source_scope']==QUAL
    report['roi_support_policy']=ROI_POLICY;report['roi_evidence_outcomes']={k:roi_outcomes[k] for k in ('value_only_correct_roi_unsupported','readable_roi_unresolved','emitted_roi_supported','emitted_roi_unsupported')}
    report['value_only_outcomes']={k:value_only[k] for k in ('readable','correct','wrong','abstain_readable')};report['value_only_readable_correctness']=value_only['correct']/value_only['readable'] if value_only['readable'] else None
    report['hidden_reason_outcomes']={k:hidden_reasons[k] for k in ('verified_hidden_reason','unverified_hidden_reason')};report['evidence_supported_frame_outcomes']={k:evidence_frames[k] for k in ('all_evidence_supported','contains_unknown_reference','any_evidence_miss')};report['all_evidence_supported_frame_rate']=evidence_frames['all_evidence_supported']/len(refs);report['by_primary_scene']= {k:dict(v) for k,v in scene.items()}
    report['match_cluster_accuracy_interval']=grouped_uncertainty(groups)
    # Optional independent review pinned after prediction, never inferred
    # by model or preflight. The runner cannot authenticate the attestation.
    if timing_review is not None or timing_review_sha is not None:
        ensure(timing_review is not None and valid_sha(timing_review_sha),'explicit timing review path and digest required')
        tdoc=read(pinned(base,timing_review,timing_review_sha));ensure(tdoc.get('schema')==SCHEMA and tdoc.get('prediction_bundle_sha256')==pred_sha and tdoc.get('timing_trace_sha256')==p['timing_trace_sha256'] and tdoc.get('source_manifest_sha256')==source_sha and tdoc.get('model_lock_sha256')==model_sha,'timing review cross-scope mismatch')
        token(tdoc,'reviewer_id');ensure(tdoc.get('independent_review') is True and tdoc.get('device')=='cpu' and type(tdoc.get('actual_cpu_threads')) is int and tdoc['actual_cpu_threads']>0,'independent actual CPU configuration review required')
        ref_checked(base,tdoc['timing_provenance_evidence'])
        verified=doc['source_scope']==QUAL and all(tdoc.get(k) is True for k in ('full_frame_scene_layout_ocr_fusion_timed','all_attempted_fields_included','same_model_scope_verified','balanced_trace_verified'))
        report['full_frame_scene_layout_ocr_fusion_timed']=verified
        report['warm_full_frame_timing'].update(cpu_threads=tdoc['actual_cpu_threads'],includes_all_attempted_fields=verified,timing_trace_same_model_scope_verified=verified,balanced_timing_trace_verified=verified)
        report['timing_review_sha256']=timing_review_sha
        isolation_pins={'truth_manifest_sha256':truth_sha,'rater1_sha256':p['rater1_sha256'],'rater2_sha256':p['rater2_sha256']}
        if tdoc.get('three_truth_digests_isolated_independently_verified') is True:
            ensure(all(tdoc.get(k)==v for k,v in isolation_pins.items()),'truth isolation review digest mismatch')
            iso=tdoc['truth_isolation_evidence'];ref_checked(base,iso)
            report['truth_isolation_review_sha256']=timing_review_sha;report['truth_isolation_evidence_sha256']=iso['sha256']
            report['three_truth_digests_isolated_independently_verified']=doc['source_scope']==QUAL
    gate=assess(report)
    result=dict(schema=SCHEMA,source_scope=doc['source_scope'],aggregate_report=report,gate_result=gate,prediction_bundle_sha256=pred_sha,scope='Aggregate only; local reviewed rights/source/ancestry/PTS claims not independently authenticated. Timing verification flags remain false unless a separately pinned independent reviewer verifies trace and actual execution. No raw images, source hashes per row, identities, prediction values or labels exported.')
    return write_private(base,output,result)
def main():
    ap=argparse.ArgumentParser(description=__doc__);sub=ap.add_subparsers(dest='phase',required=True)
    for phase in ('predict','score'):
        p=sub.add_parser(phase);p.add_argument('--base',required=True,type=Path);p.add_argument('--source-manifest',required=True);p.add_argument('--source-sha256',required=True);p.add_argument('--model-manifest',required=True);p.add_argument('--model-sha256',required=True);p.add_argument('--truth-sha256',required=True);p.add_argument('--out',required=True,type=Path)
        if phase=='predict':p.add_argument('--repeat',type=int,default=5);p.add_argument('--threads',type=int,default=1);p.add_argument('--rater1-sha256',required=True);p.add_argument('--rater2-sha256',required=True)
        else:p.add_argument('--truth-manifest',required=True);p.add_argument('--prediction',required=True);p.add_argument('--prediction-sha256',required=True);p.add_argument('--timing-review');p.add_argument('--timing-review-sha256')
    a=ap.parse_args();base=a.base.resolve();ensure(base.is_dir(),'authorized base missing')
    common=(base,a.source_manifest,a.source_sha256,a.model_manifest,a.model_sha256)
    if a.phase=='predict':h=predict_phase(*common,a.truth_sha256,a.rater1_sha256,a.rater2_sha256,a.repeat,a.threads,a.out)
    else:h=score_phase(*common,a.truth_manifest,a.truth_sha256,a.prediction,a.prediction_sha256,a.out,a.timing_review,a.timing_review_sha256)
    print(json.dumps({'phase':a.phase,'output_sha256':h,'local_private_output_written':True}))
if __name__=='__main__':main()
