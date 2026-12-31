"""Caller-confirmed damage panel -> Atlas still evidence. No automatic facts."""
from __future__ import annotations
import argparse,hashlib,io,json,re,sys
from pathlib import Path
from PIL import Image,ImageOps
P=Path(__file__).resolve().parent;E=P.parent
sys.path.insert(0,str(E.parent/'still-evidence-atlas'));from still_builder import Builder
from still_contract import bbox,canon
sys.path.insert(0,str(E/'damage-row-repeat-fast'));from fast_repeat import locate

def sha(data):return hashlib.sha256(data).hexdigest()
def overlaps(a,b):return min(a[2],b[2])>max(a[0],b[0]) and min(a[3],b[3])>max(a[1],b[1])
def valid_viewport(box,w,h):
 return bbox(box,w,h) and (box[2]-box[0])%640==0 and (box[3]-box[1])%360==0 and 1<=(box[2]-box[0])//640==(box[3]-box[1])//360<=4
def literal_number(crop,reader):
 """Require exact printed digits and punctuation consensus; never normalize into a fact."""
 if reader is None:return None
 raw=reader.read(crop);contrast=reader.read(ImageOps.autocontrast(ImageOps.grayscale(crop)).convert('RGB'))
 def good(q):return .89<=q[1]<=1 and bool(re.fullmatch(r'(?:[0-9]{1,3}(?:,[0-9]{3})+|[0-9]{1,7})',q[0].strip()))
 if good(raw) and good(contrast) and raw[0].strip()==contrast[0].strip():return raw[0].strip()
 return None

def append(builder,data,*,source_sha256,locator,group_key,scene='unknown',viewport=None,occlusions=(),reader=None,cap=12):
 """Inputs must refer to exact caller-reviewed source bytes; claim status always unknown."""
 if sha(data)!=source_sha256:raise ValueError('caller review does not match source bytes')
 if scene not in ('unknown','damage_panel_visible'):raise ValueError('unknown scene contract')
 if type(cap) is not int or not 1<=cap<=16:raise ValueError('invalid cap')
 with Image.open(io.BytesIO(data)) as im:
  rgb=im.convert('RGB');w,h=rgb.size
  if any(not bbox(q,w,h) for q in occlusions):raise ValueError('invalid occlusion rectangle')
  checked=valid_viewport(viewport,w,h)
  st=builder.still(sha=source_sha256,locator=locator,group_key=group_key,width=w,height=h,verified=True,note='Source-local review only; scene/viewport supplied by caller, not inferred. No timeline/ownership/identity.')
  if scene!='damage_panel_visible' or not checked:return dict(still_id=st,reason='caller_scene_or_viewport_unverified',row_count_candidate=None,unknown_rows=0,nonempty_literals=0)
  cfg=dict(algorithm_sha256=sha((E/'damage-row-repeat-fast/fast_repeat.py').read_bytes()),adapter_sha256=sha(Path(__file__).read_bytes()),cap=cap,ocr_enabled=reader is not None,viewport=viewport,scene_argument=scene,occlusions=list(occlusions))
  run=builder.run('damage_row_repeat_cached_atlas_adapter','1.0.0',sha(canon(cfg).encode()))
  panel=builder.subject(st,'overlay','caller-requested right damage pane')
  rr=locate(rgb,scene=scene,viewport=viewport,cap=cap);n=0;k=0
  def evidence(box,note):
    if not bbox(box,w,h):raise ValueError('invalid candidate rectangle')
    return builder.evidence(st,'geometry_reference',locator,note,box,sha(rgb.crop(box).tobytes()),'raw_rgb')
  for row in rr:
    b=row['row_bbox_xyxy'];num=row['number_bbox_candidate'];portrait=row['portrait_bbox_candidate']
    if not all(bbox(v,w,h) for v in [b,num,portrait]):continue
    sub=builder.subject(st,'hud_field','damage row hypothesis '+str(row['row_index']),panel)
    ev=[evidence(b,'Unreviewed row hypothesis; not observed row or count.'),evidence(portrait,'Unreviewed portrait-like geometry, no identity.'),evidence(num,'Unreviewed printed numeric text search region.')]
    blocked=any(overlaps(num,mask) or overlaps(b,mask) for mask in occlusions)
    value=None if blocked else literal_number(rgb.crop(num),reader)
    cs=[] if value is None else [dict(value=value,note='Exact raw literal candidate; two correlated OCR views, not probability or verified damage.')]
    builder.claim(st,sub,'hud.text_raw','machine_prediction','unknown','machine_only',run=run,note='Numeric text withheld due to caller occlusion.' if blocked else 'Candidate text only; row, ownership and semantic damage value unverified.',evidence=ev,candidates=cs)
    n+=1;k+=value is not None
  return dict(still_id=st,reason='caller_requested_candidate_review',row_count_candidate=None,unknown_rows=n,nonempty_literals=k)

def run(data,*,source_sha256,locator,group_key,scene='unknown',viewport=None,occlusions=(),reader=None,cap=12,private=True):
 b=Builder(private=private,label='Caller-requested unreviewed damage row candidates')
 info=append(b,data,source_sha256=source_sha256,locator=locator,group_key=group_key,scene=scene,viewport=viewport,occlusions=occlusions,reader=reader,cap=cap)
 return b.finish(),info
def cli():
 p=argparse.ArgumentParser();p.add_argument('frame',type=Path);p.add_argument('--source-sha256',required=True);p.add_argument('--group-key',required=True);p.add_argument('--scene',choices=['unknown','damage_panel_visible'],default='unknown');p.add_argument('--viewport',type=int,nargs=4);p.add_argument('--occlusion',type=int,nargs=4,action='append',default=[]);p.add_argument('--ocr',action='store_true');p.add_argument('--cap',type=int,default=12);p.add_argument('--allow-private-output',action='store_true');a=p.parse_args()
 if not a.allow_private_output:p.error('real source output is private; explicit opt-in required')
 reader=None
 if a.ocr:
    sys.path.insert(0,str(E.parent/'pretrained-ocr'));from probe import Reader;reader=Reader()
 doc,info=run(a.frame.read_bytes(),source_sha256=a.source_sha256,locator=str(a.frame),group_key=a.group_key,scene=a.scene,viewport=a.viewport,occlusions=a.occlusion,reader=reader,cap=a.cap)
 print(json.dumps(doc,ensure_ascii=False,allow_nan=False))
if __name__=='__main__':cli()
