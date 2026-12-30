"""Small shared contracts for an offline candidate-only inference tool."""
import hashlib,json,math,re,io,os,tempfile
from pathlib import Path
from PIL import Image
FIELDS=('phase.round_raw','lobby.level','economy.gold')
LAYOUT='legacy_square_640x640_reviewed'
H=re.compile('[0-9a-f]{64}')
def require(ok,msg):
 if not ok:raise ValueError(msg)
def sha(path):
 h=hashlib.sha256()
 with Path(path).open('rb') as f:
  for b in iter(lambda:f.read(1<<20),b''):h.update(b)
 return h.hexdigest()
def validhash(v):return isinstance(v,str) and H.fullmatch(v) is not None
def read(p):return json.loads(Path(p).read_text(),parse_constant=lambda s:(_ for _ in ()).throw(ValueError(s)))
def write(p,obj):
 p=Path(p);require(not p.exists(),'refuse existing output')
 # Atomic same-directory link; fail closed if output appears or filesystem lacks hard links.
 tmp=None
 try:
  with tempfile.NamedTemporaryFile(mode='w',encoding='utf-8',dir=p.parent,prefix='.candidate-',delete=False) as f:
   tmp=Path(f.name);f.write(json.dumps(obj,indent=2,sort_keys=True,allow_nan=False)+'\n');f.flush();os.fsync(f.fileno())
  os.link(tmp,p)
 finally:
  if tmp is not None:tmp.unlink(missing_ok=True)
def contained(root,relative):
 root=Path(root).resolve();require(isinstance(relative,str) and not Path(relative).is_absolute(),'relative path required')
 p=(root/relative).resolve();require(p.is_relative_to(root),'path escapes root');return p
def rgbhash(im):return hashlib.sha256(f'RGB:{im.width}x{im.height}:'.encode()+im.convert('RGB').tobytes()).hexdigest()
def rawhash(im):return hashlib.sha256(im.convert('RGB').tobytes()).hexdigest()
def box_valid(box,size):
 return isinstance(box,(list,tuple)) and len(box)==4 and all(type(v)==int for v in box) and 0<=box[0]<box[2]<=size[0] and 0<=box[1]<box[3]<=size[1]
def continuous_box_valid(box,size):
 return isinstance(box,(list,tuple)) and len(box)==4 and all(type(v) in (int,float) and math.isfinite(v) for v in box) and 0<=box[0]<box[2]<=size[0] and 0<=box[1]<box[3]<=size[1]
def field_value(field,v):
 require(field in FIELDS,'unknown field')
 if v is None:return
 if field==FIELDS[0]:require(type(v)==str and re.fullmatch('[1-9]-[1-9]',v),'invalid stage')
 elif field==FIELDS[1]:require(type(v)==int and 1<=v<=10,'invalid level')
 else:require(type(v)==int and 0<=v<=999,'invalid gold')
def score_value(v):
 require(v is None or (type(v) in (int,float) and math.isfinite(v) and 0<=v<=1),'invalid raw score')
def open_image(data):
 require(len(data)<=20_000_000,'source exceeds byte cap')
 with Image.open(io.BytesIO(data)) as im:
  require(im.width>0 and im.height>0 and im.width*im.height<=4_000_000,'decoded surface exceeds pixel cap')
  require(getattr(im,'n_frames',1)==1,'multiframe input unsupported; extract reviewed still first')
  return im.convert('RGB')
def compatible(field,crop):
 w,h=crop.size;return h==19 and w in ({25,26} if field==FIELDS[0] else {35} if field==FIELDS[1] else {21})
def pin(root,entries):
 out={}
 for e in entries:
  p=contained(root,e['path'])
  require(p.is_file() and validhash(e['sha256']) and sha(p)==e['sha256'],'pinned artifact mismatch')
  if 'bytes' in e:require(e['bytes']==p.stat().st_size,'pinned artifact size mismatch')
  require(e['path'] not in out,'duplicate artifact entry');out[e['path']]=e['sha256']
 return out
def check_input(r,size,visibility=True):
 permitted={'field','roi_xyxy','roi_rgb_sha256'}|({'visibility'} if visibility else set())
 require(set(r)==permitted,'unexpected crop fields: labels and neighbors prohibited')
 require(r['field'] in FIELDS and box_valid(r['roi_xyxy'],size) and validhash(r['roi_rgb_sha256']),'invalid crop evidence')
 if visibility:require(r['visibility'] in ('visible_region_reviewed','occluded_reviewed','unknown'),'visibility review value')
