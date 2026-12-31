"""Private real-body training admission and COCO geometry export (no asset copies)."""
from __future__ import annotations
import argparse,hashlib,io,json,re
from pathlib import Path
from PIL import Image,ImageOps
VERSION='tft-body-training-input/2.0'
MAX_SOURCE_BYTES=64*1024*1024
MAX_SOURCE_PIXELS=16*1024*1024
PART={'train','calibration','locked_test','diagnostic_only'}
RIGHTS={'owner_authorized_recording','explicit_training_license','generated_original'}
def require(x,msg):
 if not x:raise ValueError(msg)
def box(b,w,h):
 return type(b) is list and len(b)==4 and all(type(v) is int for v in b) and 0<=b[0]<b[2]<=w and 0<=b[1]<b[3]<=h
def contains(a,b):return a[0]<=b[0]<b[2]<=a[2] and a[1]<=b[1]<b[3]<=a[3]
def intersects(a,b):return min(a[2],b[2])>max(a[0],b[0]) and min(a[3],b[3])>max(a[1],b[1])
def read_bounded(path,limit=MAX_SOURCE_BYTES):
 with path.open('rb') as f:
    raw=f.read(limit+1)
 require(len(raw)<=limit and len(raw)>0,'source size outside local intake bounds')
 return raw
def digest(p):return hashlib.sha256(read_bounded(p)).hexdigest()
def source_image(path,expected_sha=None):
 raw=read_bounded(path);hsh=hashlib.sha256(raw).hexdigest()
 if expected_sha is not None:require(hsh==expected_sha,'source bytes hash mismatch')
 with Image.open(io.BytesIO(raw)) as im:
    w,h=im.size;require(w*h<=MAX_SOURCE_PIXELS,'image raster exceeds intake bounds');rgb=im.convert('RGB')
 return raw,rgb,hsh
def text(x):return isinstance(x,str) and bool(x.strip())
def file_under(root,name):
 require(text(name),'source path missing');p=Path(name);require(not p.is_absolute(),'relative source path required')
 q=(root/p).resolve();require(q.is_relative_to(root.resolve()) and q.is_file(),'source path outside private root or missing');return q
def compact_hash(im):
 a=im.convert('L').resize((9,8),Image.Resampling.LANCZOS);p=list(a.get_flattened_data() if hasattr(a,'get_flattened_data') else a.getdata());return sum((1<<i) for i in range(64) if p[(i//8)*9+(i%8)]>p[(i//8)*9+(i%8)+1])
def validate(doc,root):
 require(type(doc) is dict and doc.get('version')==VERSION,'version mismatch')
 policy=doc.get('split_policy','creator_disjoint');require(policy in ('creator_disjoint','within_creator_match_disjoint'),'invalid split policy')
 rows=doc.get('sources');require(type(rows) is list and rows,'no sources')
 ids=set();hashes=set();groups={k:{} for k in ['creator_group','video_group','match_group','duplicate_group']};previous=[];counts={k:dict(frames=0,body=0,neutral=0,negative_frames=0,partial_diagnostic_frames=0,ignore=0) for k in sorted(PART)}
 for r in rows:
    ident=r.get('id');require(text(ident) and ident not in ids,'duplicate or missing source id');ids.add(ident)
    part=r.get('partition');require(part in PART,'invalid partition')
    rights=r.get('rights',{});require(type(rights) is dict,'rights malformed')
    if part!='diagnostic_only':
       require(rights.get('basis') in RIGHTS and rights.get('training_allowed') is True and text(rights.get('permission_reference')),'no explicit owner/license/generator training authorization')
       require(rights.get('diagnostic_only') is not True,'diagnostic source cannot train/validate/lock test')
       if rights.get('basis')!='generated_original':
          require(rights.get('authorization_review_status')=='explicitly_reviewed' and text(rights.get('authorization_reviewed_by')) and text(rights.get('authorization_scope_note')),'real source authorization requires an explicit reviewer and scope attestation')
    require(rights.get('redistribute_allowed') is False,'this local training contract does not authorize public media export')
    for k,seen in groups.items():
       g=r.get(k);require(text(g),f'{k} required (declare conservative family when uncertain)')
       if k=='creator_group' and policy=='within_creator_match_disjoint':continue
       if g in seen:
          require(seen[g]==part,'source/creator/video/match/duplicate group leakage across partitions')
       seen[g]=part
    path=file_under(root,r.get('file'));hsh=r.get('sha256');require(isinstance(hsh,str) and re.fullmatch('[0-9a-f]{64}',hsh),'missing source SHA')
    raw,im,computed=source_image(path,hsh)
    require(hsh not in hashes,'duplicate exact source image');hashes.add(hsh)
    w,h=im.size;require(r.get('frame_size')==[w,h],'source dimensions mismatch');ph=compact_hash(im)
    # Conservative screening, exact duplicate and declared groups are mandatory.
    # Near duplicates across partitions require manual regrouping rather than allowing a silent exception.
    for old,oldpart in previous:
       if part!=oldpart:require((old^ph).bit_count()>3,'near-duplicate source risk across partitions; regroup before training')
    previous.append((ph,part))
    scene=r.get('scene');require(scene in ('gameplay','postgame','carousel','other'),'scene missing')
    coverage=r.get('coverage');require(coverage in ('exhaustive_visible','partial_diagnostic'),'coverage missing')
    if part!='diagnostic_only':require(coverage=='exhaustive_visible','partial labels cannot become training/test negatives')
    roi=r.get('review_region');require(box(roi,w,h),'review region invalid')
    reviewers=r.get('reviewers');require(type(reviewers) is list and len(reviewers)==len(set(reviewers)) and all(text(x) for x in reviewers) and len(reviewers)>=1,'reviewer identifiers required')
    if part in ('calibration','locked_test'):require(len(reviewers)>=2 and r.get('review_status')=='adjudicated','two independent reviewers and final adjudication required')
    else:require(r.get('review_status') in ('single_reviewed','adjudicated'),'review status required')
    bodies=r.get('bodies');ignores=r.get('ignore_regions')
    require(type(bodies) is list and type(ignores) is list,'body/ignore lists required')
    a=counts[part];a['frames']+=1;a['partial_diagnostic_frames']+=coverage=='partial_diagnostic'
    if coverage=='exhaustive_visible' and not bodies:
       require(r.get('verified_empty_actor_region') is True,'empty reviewed region requires explicit negative confirmation');a['negative_frames']+=1
    if bodies or coverage!='exhaustive_visible':require(r.get('verified_empty_actor_region') is False,'contradictory verified-empty assertion')
    if scene!='gameplay':require(not bodies,'non-gameplay screen is not a body-positive training image')
    for z in bodies:
       b=z.get('bbox_xyxy_px');require(box(b,w,h) and contains(roi,b),'body must be in reviewed source region')
       require(z.get('kind') in ('visible_actor','visible_neutral_actor'),'unsupported body category')
       require(z.get('visibility') in ('clear','partial_visible'),'visibility status required')
       require(z.get('zone_hint') in ('field','bench','unknown'),'source-local zone hint only')
       require(z.get('identity') is None and z.get('owner') is None and z.get('cell') is None,'no inferred identity/owner/cell in body contract')
       if z['kind']=='visible_neutral_actor':require(text(z.get('neutral_evidence_note')),'neutral requires source-supported distinct evidence')
       a['body']+=1;a['neutral']+=z['kind']=='visible_neutral_actor'
    for z in ignores:
       require(box(z.get('bbox_xyxy_px'),w,h) and contains(roi,z['bbox_xyxy_px']),'ignore region invalid')
       require(z.get('reason') in ('occluded','ambiguous_actor','overlay','unreviewable'),'ignore reason required')
       require(not any(intersects(z['bbox_xyxy_px'],v['bbox_xyxy_px']) for v in bodies),'resolved body must not overlap ignore region; split or adjudicate')
       a['ignore']+=1
 return counts
def outside(roi,w,h):
 l,t,r,b=roi;return [z for z in [[0,0,w,t],[0,b,w,h],[0,t,l,b],[r,t,w,b]] if z[0]<z[2] and z[1]<z[3]]
def coco(doc,root,partition,*,ignore_aware=False):
 counts=validate(doc,root);require(partition in ('train','calibration','locked_test'),'diagnostic-only partial sources cannot export as supervised detection')
 rows=[r for r in doc['sources'] if r['partition']==partition];require(rows,'requested split empty')
 images=[];anns=[];rid=0
 for i,r in enumerate(rows,1):
    w,h=r['frame_size'];ign=[z['bbox_xyxy_px'] for z in r['ignore_regions']]+outside(r['review_region'],w,h)
    require(ignore_aware or not ign,'mask-aware loader required: unresolved/unchecked areas are not negatives')
    images.append(dict(id=i,file_name=r['file'],width=w,height=h,source_sha256=r['sha256'],source_id=r['id'],review_region=r['review_region']))
    for z in r['bodies']:
        rid+=1;l,t,rr,b=z['bbox_xyxy_px'];anns.append(dict(id=rid,image_id=i,category_id=1,bbox=[l,t,rr-l,b-t],area=(rr-l)*(b-t),iscrowd=0,source_kind=z['kind'],source_visibility=z['visibility']))
    for q in ign:
        rid+=1;l,t,rr,b=q;anns.append(dict(id=rid,image_id=i,category_id=1,bbox=[l,t,rr-l,b-t],area=(rr-l)*(b-t),iscrowd=1,ignore=1,segmentation=[[l,t,rr,t,rr,b,l,b]],source_kind='unreviewed_ignore_region'))
 return dict(info=dict(description='Private source-owner/explicit-license/generated training annotations only; ignore-aware loader required where flagged. No gameplay identity, ownership or cell.',split_policy=doc.get('split_policy','creator_disjoint')),licenses=[],images=images,annotations=anns,categories=[dict(id=1,name='visible_body_region',supercategory='source_geometry')])
def cli():
 p=argparse.ArgumentParser();p.add_argument('manifest',type=Path);p.add_argument('private_root',type=Path);p.add_argument('--partition',choices=['train','calibration','locked_test']);p.add_argument('--ignore-aware-loader',action='store_true');p.add_argument('--allow-private-output',action='store_true');a=p.parse_args();d=json.loads(a.manifest.read_text())
 if a.partition:
    if not a.allow_private_output:p.error('annotation export is private; explicit opt-in required')
    q=coco(d,a.private_root,a.partition,ignore_aware=a.ignore_aware_loader)
 else:q=dict(split_policy=d.get('split_policy','creator_disjoint'),counts=validate(d,a.private_root))
 print(json.dumps(q,allow_nan=False))
if __name__=='__main__':cli()
