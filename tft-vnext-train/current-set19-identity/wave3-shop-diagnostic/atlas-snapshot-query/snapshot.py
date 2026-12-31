"""Use existing Atlas still store for exact reviewed shop-only private snapshots."""
import argparse,collections,hashlib,io,json,os,sys
from pathlib import Path
from PIL import Image
HERE=Path(__file__).resolve().parent
ATLAS=HERE.parents[2]/'still-evidence-atlas'
sys.path.insert(0,str(ATLAS))
from still_builder import Builder,ident
from still_store import build,read_db,evidence,counters
from still_contract import validate
H=lambda b:hashlib.sha256(b).hexdigest()
REVIEW='37f5ace41a29a0e22d5f6f1dbdaf288b6c5c1ca92d3a3449295fa5bd043c83ce'
SOURCES='2b7a4953072f97b6107fda6e43190612e036084e823204940d5e8f922eb56e45'
def read(path,h):
 b=path.read_bytes()
 if H(b)!=h:raise ValueError('input pin mismatch')
 return json.loads(b)
def import_review(acq):
 review=read(acq/'PRIVATE-wave3-own-shop-blind-geometry-receipt.json',REVIEW);source=read(acq/'PRIVATE-youtube-wave3-own-shop-review.json',SOURCES)
 assert review['model_outputs_consulted'] is False
 src={r['sha256']:r for r in source};assert len(src)==3 and len(review['frames'])==3
 b=Builder(private=True,label='Private reviewed Wave3 shop literals and geometry, no canonical unit identity');reviewer=ident('reviewer',REVIEW)
 seen=set()
 for fr in review['frames']:
  h=fr['source_sha256'];assert h in src and h not in seen;seen.add(h);m=src[h]
  base=(acq/'private').resolve();p=(base/m['local_name']).resolve();assert p.is_relative_to(base)
  raw=p.read_bytes();assert H(raw)==h and m['verified'] and m['dimensions']==fr['dimensions']==[1280,720]
  im=Image.open(io.BytesIO(raw)).convert('RGB');assert im.size==(1280,720) and H(im.tobytes())==fr['source_rgb_sha256']
  s=b.still(sha=h,locator='private-approved-sha:'+h,group_key=ident('uploader_group',m['creator_or_uploader']),width=im.width,height=im.height,viewport=fr['reviewed_viewport_xyxy'],publication_status='listing_recency_only',verified=True,note='Rendered static source only; exact capture patch/date/viewport/native/owner unknown. No timeline; displayed card offer slot literals only.')
  parent=b.subject(s,'screen','screen')
  for j,row in enumerate(fr['slots']):
   idx=row['slot_index'];status=row['status']
   local='indexed-slot-'+str(idx) if idx is not None else 'unindexed-visible-record-'+str(j+1)
   if idx is not None:assert type(idx) is int and 1<=idx<=5
   sub=b.subject(s,'shop_slot',local,parent)
   ev={}
   for field in ('card','name','price'):
    box=row[field+'_roi'];rh=row[field+'_pixel_sha256']
    if box is None:assert rh is None;continue
    assert 0<=box[0]<box[2]<=im.width and 0<=box[1]<box[3]<=im.height and H(im.crop(box).tobytes())==rh
    ev[field]=b.evidence(s,'visible_pixels',h+'#'+local+'-'+field,'Direct manually bounded ROI. Exact source pixels; visual only.',box,rh,'raw_rgb')
   ctx=b.evidence(s,'review_note',h+'#'+local,'Manual review record. Unindexed local display order is not absolute five-slot position; unknown remains unknown.')
   ce=ev.get('card',ctx)
   def claim(subject,field,value,basis,e,why):
    b.claim(s,subject,field,'manual_label','known' if value is not None else 'unknown',basis if value is not None else 'unknown',value=value,reviewer=reviewer,evidence=[e],note=why)
   claim(sub,'geometry.shop_slot',row['card_roi'],'reviewed_geometry',ce,'Reviewed bounded card face, not native viewport or body.')
   occupied=True if status=='visible_occupied' and 'card' in ev else False if status=='visible_empty' and 'card' in ev else None
   claim(sub,'slot.occupied',occupied,'visible_pixels',ce,'Visible displayed shop offer occupancy only; not board unit ownership or deployment.')
   claim(sub,'slot.visibility',True if status in ('visible_empty','visible_occupied') and 'card' in ev else None,'visible_pixels',ce,'Direct bounded face visible; partial/obscured is unknown.')
   claim(sub,'shop.identity',None,'unknown',ce,'Canonical identity withheld; literal text does not establish source capture patch/catalog bridge.')
   for k in ('name','price'):
    q=b.subject(s,'hud_field',local+'#printed-'+k,sub);v=row['printed_'+k]
    if v is not None:assert k in ev;v=str(v)
    claim(q,'hud.text_raw',v,'visible_text',ev.get(k,ctx),'Printed shop '+k+' literal; not canonical identity or own-player gold.')
 return b.finish()
def snapshot(d,source_sha):
 ix=validate(d);srows=[s for s in d['stills'] if ix['sources'][s['source_id']]['sha256']==source_sha]
 if len(srows)!=1:raise ValueError('exact known source SHA required')
 s=srows[0];out=[]
 for sub in [x for x in d['subjects'] if x['still_id']==s['id'] and x['kind']=='shop_slot']:
  label=sub['local_label'];indexed=label.startswith('indexed-slot-');index=int(label.split('-')[-1]) if indexed else None
  if indexed and not 1<=index<=5:raise ValueError('invalid indexed slot')
  fields={}
  for q in [sub]+[x for x in d['subjects'] if x['parent_subject_id']==sub['id']]:
   for c in [x for x in d['claims'] if x['subject_id']==q['id']]:
    if c['origin']!='manual_label':continue
    key=q['local_label'].rsplit('#',1)[-1] if q!=sub else c['field']
    if key in fields:raise ValueError('ambiguous current review claim')
    fields[key]={'status':c['status'],'value':c['value'],'claim_id':c['id']}
  out.append({'slot_subject':sub['id'],'absolute_slot_index':index,'local_record_label':label,'fields':fields})
 if len({r['absolute_slot_index'] for r in out if r['absolute_slot_index'] is not None})!=sum(r['absolute_slot_index'] is not None for r in out):raise ValueError('duplicate indexed slot')
 # Absence of a reviewed index is not emptiness. No new claims inserted.
 missing=[i for i in range(1,6) if i not in {x['absolute_slot_index'] for x in out}]
 return {'source_sha256':source_sha,'capture_status':s['capture_status'],'patch_status':s['patch_status'],'temporal_scope':'still_only','absolute_slots_without_indexed_review':missing,'reviewed_slot_records':out}
def write_private(p,d):
 fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
 with os.fdopen(fd,'w') as x:json.dump(d,x,indent=2);x.write('\n')
def actual(acq,priv):
 d=import_review(acq);db=priv/'wave3-reviewed-only.sqlite';build(d,db,private=True);roundtrip=read_db(db,private=True);assert roundtrip==d
 notes=collections.Counter();snaps=[]
 ix=validate(d)
 for s in d['stills']:
  sh=ix['sources'][s['source_id']]['sha256'];q=snapshot(roundtrip,sh);snaps.append(q)
  notes['snapshots']+=1;notes['absolute_slots_unreviewed']+=len(q['absolute_slots_without_indexed_review'])
  for slot in q['reviewed_slot_records']:
   notes['indexed_slots' if slot['absolute_slot_index'] is not None else 'unindexed_records']+=1
   f=slot['fields']
   for k in ('geometry.shop_slot','slot.occupied','slot.visibility','shop.identity','printed-name','printed-price'):
    v=f[k];notes[k+'_'+v['status']]+=1
    if v['status']!='known':assert v['value'] is None
    ev=evidence(roundtrip,v['claim_id']);assert ev['source']['sha256']==sh and ev['still']['id']==s['id']
   occ=f['slot.occupied']
   if occ['status']=='known':notes['observed_occupied' if occ['value'] else 'observed_empty']+=1
   assert f['shop.identity']['status']=='unknown' and f['shop.identity']['value'] is None
 assert notes['indexed_slots']==10 and notes['unindexed_records']==3 and notes['absolute_slots_unreviewed']==5
 assert notes['printed-name_known']==notes['printed-price_known']==9 and notes['shop.identity_unknown']==13
 # Validate existing Atlas scope gate still refuses read by default.
 try:read_db(db);raise AssertionError('private read not blocked')
 except ValueError:pass
 write_private(priv/'wave3-snapshots.json',snaps)
 return {'scope':'Actual existing Atlas private diagnostic database, three source-exact static snapshots. No raw or literal values included in this aggregate; manual reviewed geometry/occupancy/literals only, canonical identity withheld, no missing-slot inference. Unknown index records are not board/ownership or absolute five-slot claims.','source_review_sha256':REVIEW,'counts':dict(notes),'sqlite_exact_roundtrip':True,'explicit_private_read_guard':True,'source_bound_evidence_lookup_verified':sum(len(row['fields']) for sn in snaps for row in sn['reviewed_slot_records']),'known_machine_facts':counters(roundtrip)['known_machine_facts'],'current_live_qualification':False}
if __name__=='__main__':
 p=argparse.ArgumentParser();q=p.add_subparsers(dest='cmd',required=True);a=q.add_parser('verify-real');a.add_argument('acq',type=Path);a.add_argument('private',type=Path);a.add_argument('aggregate',type=Path)
 a=q.add_parser('query-private');a.add_argument('db',type=Path);a.add_argument('source_sha');a.add_argument('output',type=Path);a.add_argument('--private-local',action='store_true');a=p.parse_args()
 if a.cmd=='verify-real':
  if a.aggregate.exists():raise SystemExit('no overwrite')
  d=actual(a.acq,a.private)
  with a.aggregate.open('x') as f:json.dump(d,f,indent=2);f.write('\n')
  print(json.dumps(d,indent=2))
 else:
  if not a.private_local:raise SystemExit('private-local explicit flag required')
  write_private(a.output,snapshot(read_db(a.db,private=True),a.source_sha))
  print('Wrote local private snapshot.')
