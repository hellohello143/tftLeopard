"""Local-only, source-bound manual annotation/review. No model outputs accepted.

Two separate reviewer submissions may be compared; discrepancy remains explicit.
Only agreed, source-local literal/geometry fields can export to existing panel
and palette-query contracts. Canonical identity, owner, deployment and item
identity are never assigned. The server is loopback-only and optional.
"""
from __future__ import annotations
import argparse,copy,hashlib,io,json,re,secrets
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from urllib.parse import urlsplit
from PIL import Image
from timed_inference_scheduler import file_checked,rational,SCHEMA as TIME_SCHEMA
SCHEMA='tftleopard-local-annotation/1.0';VIS={'visible','partial','hidden','unknown'}
ROLES={'plausible_unit_body','uncertain_actor','avatar_like','prop_like','effect_like','other'}
REL={'direct_visible_selection','contextual_selection','not_observed','unknown'}
def sha(x):return hashlib.sha256(x).hexdigest()
def digest(x):return isinstance(x,str)and re.fullmatch('[0-9a-f]{64}',x)is not None
def key(x):return isinstance(x,str)and re.fullmatch('[A-Za-z0-9_.-]{1,100}',x)is not None and x not in ('.','..')
def text(x,maxlen=200):return isinstance(x,str)and bool(x.strip())and len(x)<=maxlen
def strict(x,keys):
 if not isinstance(x,dict)or set(x)!=set(keys):raise ValueError('unexpected annotation fields')
def valid_box(b,size):
 if not isinstance(b,list)or len(b)!=4 or not all(type(x)is int for x in b)or not 0<=b[0]<b[2]<=size[0]or not 0<=b[1]<b[3]<=size[1]:raise ValueError('invalid source-local bbox')
 return b
def intersects(a,b):return max(0,min(a[2],b[2])-max(a[0],b[0]))*max(0,min(a[3],b[3])-max(a[1],b[1]))
def iou(a,b):
 if a is None or b is None:return 0.0
 x=intersects(a,b);u=(a[2]-a[0])*(a[3]-a[1])+(b[2]-b[0])*(b[3]-b[1])-x;return x/u if u else 0.0
def contains(a,b):return a is not None and b is not None and a[0]<=b[0]<b[2]<=a[2] and a[1]<=b[1]<b[3]<=a[3]
def write_exclusive(path,obj):
 b=(json.dumps(obj,sort_keys=True,indent=2,ensure_ascii=False)+'\n').encode();Path(path).parent.mkdir(parents=True,exist_ok=True)
 with Path(path).open('xb')as f:f.write(b)
 return sha(b)
def read_checked(base,ref):
 p=file_checked(base,ref);b=p.read_bytes()
 if sha(b)!=ref['sha256']:raise ValueError('source or index changed during read')
 return b
class Session:
 def __init__(self,base,manifest):
  self.base=Path(base).resolve();p=Path(manifest).resolve()
  if self.base not in p.parents:raise ValueError('manifest outside local base')
  raw=p.read_bytes();self.manifest_sha256=sha(raw);m=json.loads(raw)
  strict(m,('schema_version','sources'))
  if m['schema_version']!=SCHEMA or not isinstance(m['sources'],list)or not m['sources']:raise ValueError('invalid annotation manifest')
  self.sources={};self.timing={};exact_scene={}
  for s in m['sources']:
   strict(s,('source_id','file','sha256','native_size','group_key','scene_key','same_scene_upgrade_of','timing'))
   if not all(key(s[k])for k in ('source_id','group_key','scene_key'))or s['source_id']in self.sources or not digest(s['sha256'])or not isinstance(s['native_size'],list)or len(s['native_size'])!=2 or not all(type(z)is int and z>0 for z in s['native_size'])or not text(s['file'],4096):raise ValueError('invalid source manifest row')
   group_scene=(s['group_key'],s['scene_key']);old=exact_scene.setdefault(s['sha256'],group_scene)
   if old!=group_scene:raise ValueError('one exact raster cannot be declared independent across groups/scenes')
   self.sources[s['source_id']]=copy.deepcopy(s)
  for k,s in self.sources.items():
   upgrade=s['same_scene_upgrade_of']
   if upgrade is not None:
    u=self.sources.get(upgrade)
    if u is None or upgrade==k or u['group_key']!=s['group_key']or u['scene_key']!=s['scene_key']or u['sha256']==s['sha256']or not all(a>b for a,b in zip(s['native_size'],u['native_size'])):raise ValueError('invalid same-scene resolution upgrade')
   if s['timing']is not None:self.timing[k]=self._timing(s)
  # Distinct exact raster bytes may share group and scene by explicit caller claim.
 def _timing(self,s):
  t=s['timing'];strict(t,('asset','index','frame_id'))
  asset=t['asset'];idx=t['index'];file_checked(self.base,asset)
  if asset.get('kind')not in ('user_provided_video','user_provided_frame_sequence','generated_fixture_sequence'):raise ValueError('unsupported temporal asset kind')
  doc=json.loads(read_checked(self.base,idx));basis='generated_fixture_pts'if asset['kind']=='generated_fixture_sequence'else 'reviewed_explicit_pts'
  if doc.get('schema_version')!=TIME_SCHEMA or doc.get('asset_sha256')!=asset['sha256']or doc.get('basis')!=basis or not isinstance(doc.get('rows'),list):raise ValueError('invalid temporal index')
  matches=[x for x in doc['rows'] if x.get('frame_id')==t['frame_id']]
  if len(matches)!=1:raise ValueError('timestamp row missing or duplicate')
  r=matches[0]
  if r.get('source_sha256')!=s['sha256']or r.get('frame_size')!=s['native_size']or r.get('timestamp_reviewed')is not True or not text(r.get('timestamp_reviewer_id')):raise ValueError('timestamp not source-bound reviewed')
  rational(r.get('pts'),r.get('time_base'))
  return {'asset_sha256':asset['sha256'],'timestamp_index_sha256':idx['sha256'],'frame_id':r['frame_id'],'pts':r['pts'],'time_base':r['time_base'],'basis':basis,'assertion_only':True}
 def frame(self,source_id):
  s=self.sources[source_id];raw=read_checked(self.base,{'file':s['file'],'sha256':s['sha256']})
  with Image.open(io.BytesIO(raw))as src:
   fmt=src.format;im=src.convert('RGB')
  if list(im.size)!=s['native_size']:raise ValueError('native source dimension mismatch')
  # Render exact canonical RGB plane in PNG, not browser-specific EXIF/ICC path.
  buf=io.BytesIO();im.save(buf,format='PNG');meta={k:s[k]for k in ('source_id','sha256','native_size','group_key','scene_key','same_scene_upgrade_of')}
  meta.update(raster_rgb_sha256=sha(im.tobytes()),manifest_sha256=self.manifest_sha256,timing=self.timing.get(source_id),source_encoding=fmt,display_encoding='PNG from exact Pillow RGB plane; original hash retained')
  return im,buf.getvalue(),meta
 def review(self,source_id,reviewer,draft):
  if not key(reviewer):raise ValueError('invalid local reviewer key')
  im,_,meta=self.frame(source_id);return validate_draft(im,meta,reviewer,draft)

def region(im,visibility,b):
 if visibility not in VIS:raise ValueError('unknown visibility status')
 if visibility in ('hidden','unknown'):
  if b is not None:raise ValueError('hidden/unknown observation cannot carry visible ROI')
  return {'visibility':visibility,'bbox_xyxy_px':None,'crop_rgb_sha256':None}
 if b is None:
  if visibility=='visible':raise ValueError('visible observation needs native bbox')
  return {'visibility':visibility,'bbox_xyxy_px':None,'crop_rgb_sha256':None}
 valid_box(b,im.size);return {'visibility':visibility,'bbox_xyxy_px':b,'crop_rgb_sha256':sha(im.crop(b).tobytes())}

def validate_draft(im,meta,reviewer,draft):
 strict(draft,('panel','bodies','relation'));p=draft['panel'];strict(p,('visibility','bbox_xyxy_px','name'))
 panel=region(im,p['visibility'],p['bbox_xyxy_px']);n=p['name'];strict(n,('visibility','bbox_xyxy_px','literal'));name=region(im,n['visibility'],n['bbox_xyxy_px'])
 if n['visibility']=='visible' and (p['visibility']not in ('visible','partial')or not text(n['literal'])or not contains(p['bbox_xyxy_px'],n['bbox_xyxy_px'])):raise ValueError('visible literal name must be contained in reviewed visible/partial panel')
 if n['visibility']!='visible' and n['literal']is not None:raise ValueError('no literal for partial/hidden/unknown name')
 if n['bbox_xyxy_px']is not None and not contains(p['bbox_xyxy_px'],n['bbox_xyxy_px']):raise ValueError('name ROI outside panel')
 name['literal']=n['literal'];panel['name']=name
 if not isinstance(draft['bodies'],list)or len(draft['bodies'])>80:raise ValueError('invalid body candidates')
 bodies=[];seen=set()
 for b in draft['bodies']:
  strict(b,('body_id','role','visibility','bbox_xyxy_px'))
  if not key(b['body_id'])or b['body_id']in seen or b['role']not in ROLES:raise ValueError('invalid body candidate key/role')
  seen.add(b['body_id']);bodies.append({'body_id':b['body_id'],'role':b['role'],**region(im,b['visibility'],b['bbox_xyxy_px'])})
 r=draft['relation'];strict(r,('status','body_id','evidence_bbox_xyxy_px','competing_target_unresolved','note'))
 if r['status']not in REL or type(r['competing_target_unresolved'])is not bool or not isinstance(r['note'],str)or len(r['note'])>500:raise ValueError('invalid relation status')
 body=next((b for b in bodies if b['body_id']==r['body_id']),None);relation=copy.deepcopy(r);relation['evidence_rgb_sha256']=None
 if r['status']in ('direct_visible_selection','contextual_selection'):
  if body is None or body['bbox_xyxy_px']is None or body['visibility']not in ('visible','partial')or p['visibility']not in ('visible','partial')or name['visibility']!='visible':raise ValueError('relation needs reviewed local panel name and body candidate')
  b=valid_box(r['evidence_bbox_xyxy_px'],im.size);relation['evidence_rgb_sha256']=sha(im.crop(b).tobytes())
  if r['status']=='direct_visible_selection'and (body['visibility']!='visible'or body['role']!='plausible_unit_body'or r['competing_target_unresolved']or not intersects(b,body['bbox_xyxy_px'])):raise ValueError('direct relation requires explicit visible plausible body, overlap, and no unresolved competing target')
 elif r['body_id']is not None or r['evidence_bbox_xyxy_px']is not None:raise ValueError('unknown/not observed relation cannot name a target or evidence ROI')
 return {'schema_version':SCHEMA,'source':meta,'reviewer_key':reviewer,'panel':panel,'bodies':bodies,'relation':relation,'canonical_identity':None,'owner':None,'deployment':None,'item_identity':None,'review_scope':'manual_source_local_assertions_only_no_automatic_identity'}

def _draft_from_review(r):
 p=r['panel'];n=p['name'];rel=r['relation']
 return {'panel':{'visibility':p['visibility'],'bbox_xyxy_px':p['bbox_xyxy_px'],'name':{'visibility':n['visibility'],'bbox_xyxy_px':n['bbox_xyxy_px'],'literal':n['literal']}},'bodies':[{k:b[k]for k in ('body_id','role','visibility','bbox_xyxy_px')}for b in r['bodies']],'relation':{k:rel[k]for k in ('status','body_id','evidence_bbox_xyxy_px','competing_target_unresolved','note')}}
def read_review(session,path):
 p=Path(path);raw=p.read_bytes();r=json.loads(raw);source=r.get('source')or {};v=session.review(source.get('source_id'),r.get('reviewer_key'),_draft_from_review(r))
 if r!=v:raise ValueError('review record differs from exact revalidation')
 return r,sha(raw)

def consensus(session,left,right):
 a,ha=read_review(session,left);b,hb=read_review(session,right)
 if a['source']!=b['source']or a['reviewer_key']==b['reviewer_key']:raise ValueError('two distinct reviewers of exact same raster/index required')
 s=a['source'];h=s['sha256'];reviewers=[a['reviewer_key'],b['reviewer_key']];p=a['panel'];q=b['panel'];dis=[]
 # Numeric geometry threshold is a correspondence criterion, not model truth.
 def region_agreement(x,y,label):
  if x['visibility']!=y['visibility']:
   dis.append(label+'_visibility');return False
  if x['bbox_xyxy_px']is None and y['bbox_xyxy_px']is None:return True
  if iou(x['bbox_xyxy_px'],y['bbox_xyxy_px'])<.5:
   dis.append(label+'_geometry');return False
  return True
 pa=region_agreement(p,q,'panel');na=region_agreement(p['name'],q['name'],'literal_name');literal=p['name']['literal']==q['name']['literal']
 if not literal:dis.append('literal_name_text')
 panel_ok=pa and na and literal and p['visibility']in ('visible','partial')and p['name']['visibility']=='visible'
 # Mutually unique overlap across all reviewer-visible candidates, no fuzzy forced pairing.
 def pairs(x,y):return [z for z in y if iou(x['bbox_xyxy_px'],z['bbox_xyxy_px'])>=.5]
 matches={};body_out=[]
 for x in a['bodies']:
  yy=pairs(x,b['bodies']);y=yy[0]if len(yy)==1 else None
  if y is None or len(pairs(y,a['bodies']))!=1:
   dis.append('left_unmatched_body:'+x['body_id']);continue
  if x['role']!=y['role']or x['visibility']!=y['visibility']:
   dis.append('body_role_or_visibility:'+x['body_id']+':'+y['body_id']);continue
  matches[x['body_id']]=y['body_id']
  if x['bbox_xyxy_px']is not None and x['visibility']in ('visible','partial'):
   body_out.append({'observation_id':x['body_id'],'source_sha256':h,'bbox_xyxy_px':x['bbox_xyxy_px'],'crop_rgb_sha256':x['crop_rgb_sha256'],'visual_role':x['role']if x['visibility']=='visible' else 'uncertain_actor','reviewers':reviewers,'other_review_body_id':y['body_id'],'other_review_bbox_xyxy_px':y['bbox_xyxy_px'],'other_review_crop_rgb_sha256':y['crop_rgb_sha256']})
 for y in b['bodies']:
  if y['body_id']not in matches.values():dis.append('right_unmatched_body:'+y['body_id'])
 ra=a['relation'];rb=b['relation'];rel_ok=False;rel_status='unknown';body_match=next((x for x in body_out if x['observation_id']==ra['body_id']),None)
 if ra['status']!=rb['status']:dis.append('relation_status')
 elif ra['status']in ('direct_visible_selection','contextual_selection'):
  if panel_ok and body_match and matches.get(ra['body_id'])==rb['body_id']and iou(ra['evidence_bbox_xyxy_px'],rb['evidence_bbox_xyxy_px'])>=.5 and ra['competing_target_unresolved']==rb['competing_target_unresolved']:
   rel_ok=True;rel_status=ra['status']
  else:dis.append('relation_target_or_geometry')
 else:rel_ok=True;rel_status=ra['status']
 panel_query=None;selected=None
 if panel_ok:
  panel_query={'source_sha256':h,'reviewed_visible_panel':True,'reviewers':reviewers,'name_bbox':p['name']['bbox_xyxy_px'],'name_roi_sha256':p['name']['crop_rgb_sha256'],'printed_name':p['name']['literal']}
  selected={'source_sha256':h,'native_size':s['native_size'],'capture_patch':None,'timestamp':None,'owner':None,'panel':{'source_sha256':h,'verified':True,'reviewers':reviewers,'printed_name':p['name']['literal'],'outer_bbox':p['bbox_xyxy_px'],'outer_bbox_roi_sha256':p['crop_rgb_sha256']},'body':None,'selection':None}
  if rel_ok and rel_status=='direct_visible_selection'and not ra['competing_target_unresolved']:
   selected['body']={'source_sha256':h,'verified':True,'reviewers':reviewers,'bbox':body_match['bbox_xyxy_px'],'bbox_roi_sha256':body_match['crop_rgb_sha256']}
   selected['selection']={'source_sha256':h,'verified':True,'reviewers':reviewers,'direct_visible_selection':True,'evidence_kind':'unambiguous_visible_selection','competing_target_unresolved':False,'selection_bbox':ra['evidence_bbox_xyxy_px'],'selection_bbox_roi_sha256':ra['evidence_rgb_sha256']}
 return {'schema_version':'tftleopard-local-annotation-consensus/1.0','source':s,'reviewer_keys':reviewers,'review_document_sha256':[ha,hb],'review_method':'two supplied reviewer records, no authentication of reviewer independence; first exact bbox retained, no averaged geometry','literal_agreement':panel_ok,'body_match_count':len(body_out),'discrepancies':dis,'relation_consensus_status':rel_status if rel_ok else 'unknown','relation_body_observation_id':ra['body_id']if rel_ok and rel_status in ('direct_visible_selection','contextual_selection')else None,'palette_query_panel_review':panel_query,'palette_query_body_proposals':body_out,'selected_panel_evidence_record':selected,'competitor_set_complete_verified':False,'canonical_identity':None,'owner':None,'deployment':None,'item_identity':None,'temporal_relation':None}

def coverage(session):
 s=list(session.sources.values());return {'raster_rows':len(s),'exact_unique_rasters':len({x['sha256']for x in s}),'source_groups':len({x['group_key']for x in s}),'distinct_declared_scenes':len({(x['group_key'],x['scene_key'])for x in s}),'same_scene_resolution_upgrades':sum(x['same_scene_upgrade_of']is not None for x in s),'explicit_timestamp_rows':len(session.timing),'scope':'Manifest-declared group/scene relations; not independent source or gameplay proof.'}

def serve(session,source_id,reviewer,output,port):
 if not key(reviewer):raise ValueError('reviewer key must be local safe identifier')
 _,png,meta=session.frame(source_id);token=secrets.token_urlsafe(32);output=Path(output).resolve()
 html=(Path(__file__).with_name('annotation_review.html').read_text()).replace('__TOKEN__',token).encode()
 class Handler(BaseHTTPRequestHandler):
  def log_message(self,*args):pass
  def _respond(self,code,ctype,body):
   self.send_response(code);self.send_header('Content-Type',ctype);self.send_header('Content-Length',str(len(body)));self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.send_header('Referrer-Policy','no-referrer');self.send_header('Cross-Origin-Resource-Policy','same-origin');self.send_header('Content-Security-Policy',"default-src 'none'; img-src 'self'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'");self.end_headers();self.wfile.write(body)
  def _json(self,code,o):self._respond(code,'application/json; charset=utf-8',json.dumps(o,ensure_ascii=False).encode())
  def _host(self):return self.headers.get('Host')==f'127.0.0.1:{self.server.server_port}'
  def do_GET(self):
   if not self._host():return self._json(403,{'error':'loopback host required'})
   path=urlsplit(self.path).path
   if path=='/':return self._respond(200,'text/html; charset=utf-8',html)
   if path=='/api/source':return self._json(200,{'source':meta,'reviewer_key':reviewer})
   if path=='/raster.png':return self._respond(200,'image/png',png)
   return self._json(404,{'error':'not found'})
  def do_POST(self):
   if not self._host()or self.headers.get('Origin')!=f'http://127.0.0.1:{self.server.server_port}'or self.headers.get('X-Review-Token')!=token:return self._json(403,{'error':'local review origin/token required'})
   if self.path!='/api/save' or self.headers.get_content_type()!='application/json':return self._json(404,{'error':'not found'})
   try:
    length=int(self.headers.get('Content-Length','0'))
    if not 1<=length<=200_000:return self._json(413,{'error':'annotation too large'})
    draft=json.loads(self.rfile.read(length));record=session.review(source_id,reviewer,draft)
    if record['source']!=meta:raise ValueError('source changed since display')
    h=write_exclusive(output,record);return self._json(200,{'saved':True,'review_sha256':h,'scope':'local private review; no upload, no identity assignment'})
   except FileExistsError:return self._json(409,{'error':'review already saved; independent review files are never overwritten'})
   except (ValueError,KeyError,TypeError,UnicodeError)as e:return self._json(400,{'error':str(e)[:300]})
 with ThreadingHTTPServer(('127.0.0.1',port),Handler)as server:
  print(f'Open http://127.0.0.1:{server.server_port}/ locally. Reviewer {reviewer}. Never exposed externally. Stop with Ctrl+C.',flush=True)
  try:server.serve_forever()
  except KeyboardInterrupt:pass

def main():
 p=argparse.ArgumentParser();p.add_argument('--base',required=True,type=Path);p.add_argument('--manifest',required=True,type=Path);sub=p.add_subparsers(dest='command',required=True)
 s=sub.add_parser('serve');s.add_argument('--source',required=True);s.add_argument('--reviewer',required=True);s.add_argument('--output',required=True,type=Path);s.add_argument('--port',type=int,default=0)
 s=sub.add_parser('record');s.add_argument('--source',required=True);s.add_argument('--reviewer',required=True);s.add_argument('--draft',required=True,type=Path);s.add_argument('--output',required=True,type=Path)
 s=sub.add_parser('compare');s.add_argument('--left',required=True,type=Path);s.add_argument('--right',required=True,type=Path);s.add_argument('--output',required=True,type=Path)
 sub.add_parser('coverage');a=p.parse_args();session=Session(a.base,a.manifest)
 if a.command=='serve':serve(session,a.source,a.reviewer,a.output,a.port)
 elif a.command=='record':print(write_exclusive(a.output,session.review(a.source,a.reviewer,json.loads(a.draft.read_text()))))
 elif a.command=='compare':print(write_exclusive(a.output,consensus(session,a.left,a.right)))
 else:print(json.dumps(coverage(session),indent=2))
if __name__=='__main__':main()
