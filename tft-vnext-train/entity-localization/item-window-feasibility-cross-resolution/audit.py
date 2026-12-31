"""Exact geometry-only feasibility across previously frozen selected square groups."""
from pathlib import Path
import hashlib,json
import numpy as np
from PIL import Image
from scipy.optimize import linear_sum_assignment
from collections import defaultdict
def sha(raw):return hashlib.sha256(raw).hexdigest()
ROOT=Path.cwd();base=ROOT/'tft-vnext-train/modern-global-acquisition';entity=ROOT/'tft-vnext-train/entity-localization'
def pin(p,d):
 b=p.read_bytes();assert sha(b)==d,p;return b
def verify_source(p,h,dims,refs_with_hash=()):
 pin(p,h)
 with Image.open(p) as im:
  assert list(im.size)==list(dims)
  if refs_with_hash:
   rgb=im.convert('RGB')
   for q in refs_with_hash:
    assert sha(rgb.crop(q['xyxy']).tobytes())==q['rgb_sha256']
def geometries(sw,sh,whole):
 w=704; h=round(w*sh/sw);assert sw>=96 and sh>=72 and 160<=h<=875
 ystart,xstart=round(.10*h),round(.08*w)
 dense=[]
 for tr in (3,4,5,6,7,8):
  if whole:
   y=tr+(ystart-tr)%2;x=tr+(xstart-tr)%2
   yy,xx=np.mgrid[y:h-tr+1:2,x:w-tr+1:2]
  else: yy,xx=np.mgrid[ystart:round(.80*h):2,xstart:round(.92*w):2]
  dense.append(np.stack([(xx-tr).ravel(),(yy-tr).ravel(),(xx+tr).ravel(),(yy+tr).ravel()],axis=1))
 return np.rint(np.concatenate(dense)*np.array([sw/w,sh/h,sw/w,sh/h])).astype(np.int32)
def assess(a,b):
 b=np.asarray(b,dtype=float).reshape(-1,4)
 if not len(b):return {'refs':0,'iou_exists':0,'iou_matches':0,'center_exists':0,'center_matches':0}
 best={'refs':len(b)}
 for metric in ('iou','center'):
  valid=np.zeros(len(b),bool);gs=[];qs=[]
  for i in range(0,len(a),32768):
   v=a[i:i+32768].astype(float)
   if metric=='iou':
    inter=np.maximum(0,np.minimum(v[:,None,2:],b[None,:,2:])-np.maximum(v[:,None,:2],b[None,:,:2])).prod(2)
    q=inter/((v[:,2:]-v[:,:2]).prod(1)[:,None]+(b[:,2:]-b[:,:2]).prod(1)[None,:]-inter);good=q>=.5
   else:
    d=np.linalg.norm((v[:,None,:2]+v[:,None,2:])*.5-(b[None,:,:2]+b[None,:,2:])*.5,axis=2)
    good=d<=6;q=np.maximum(0,1-d/6)
   valid|=good.any(0);m=good.any(1)
   if m.any():gs.append(good[m]);qs.append(q[m])
  hits=0
  if gs:
   g=np.concatenate(gs);q=np.concatenate(qs);i,j=linear_sum_assignment(g*(min(g.shape)+1+q),maximize=True);hits=int(g[i,j].sum())
  best[metric+'_exists']=int(valid.sum());best[metric+'_matches']=hits
 return best
def frozen():
 pin(entity/'fast-region-proposals/item_shapes.py','bd3e68035d8008ee863839713b7e94e7dfb912f880de28874040ed2ac359f0e1')
 old=json.loads(pin(entity/'editorial-item-geometry/private/frozen-review-v1.json','9a8bb3a1f3cacbddc2617f2ec4ea83a3f868e34dcd65a278f9dc1015f5a809df'))
 oldman=json.loads(pin(base/'PRIVATE-editorial-dec31-manifest.json','081ecb0d13a776409b6fde0486f09b32e8f9556c73173ef015e222475cce7af8'))
 by={z['file']:z for z in oldman['new_sources']}
 for z in old['frames']:
  assert by[z['source_file']]['content_sha256']==z['sha256']
  verify_source(base/'private'/z['source_file'],z['sha256'],z['framesize'])
  yield 'editorial_1024',tuple(z['framesize']),{'all':[b for g in z['group_boxes'] for b in g['visible']], 'world':[b for g in z['group_boxes'] if not g.get('panel',False) for b in g['visible']], 'panel':[b for g in z['group_boxes'] if g.get('panel',False) for b in g['visible']]}
 p=base/'private/ggfactory-dec30-vladimir'
 z=json.loads(pin(p/'BLIND-RECEIPT.json','d25a2e2ad10d893921248f2a017534fc17425eed73bb6a83b7fc4edcc09de356'))
 m=json.loads(pin(p/'SOURCE.json','3a430ad52da508ff5d7d240b60a9a0e39c75a2ffe0833d1660caaecc12436fa8'));assert z['source_sha256']==m['sha256'] and z['source_manifest_sha256']==sha((p/'SOURCE.json').read_bytes())
 verify_source(p/m['local_name'],z['source_sha256'],z['dimensions'],z['full_square'])
 yield 'crowd_1600',tuple(z['dimensions']),{'all':[q['xyxy'] for q in z['full_square']]}
 p=base/'private/dec29-30-publisher-redacted';z=json.loads(pin(p/'BLIND-ITEM-RECEIPT.json','2a1d023f0e6be8da840ce0175755e2243375b2cc85eca0fabe29b7c7fddd1995'))
 m=json.loads(pin(p/'SOURCE.json','2c2fd7159975838292ae4ed497eeb87f8ca35a85d783b62108696ecd5d693bda'))
 assert z['source_manifest_sha256']==sha((p/'SOURCE.json').read_bytes())
 c=z['combat'];match=next(x for x in m['rows'] if x['local_name']==c['file']);assert c['source_sha256']==match['derived_sha256']
 verify_source(p/c['file'],c['source_sha256'],[1280,720],c['full_square'])
 yield 'cropped_combat_1280',(1280,720),{'all':[q['xyxy'] for q in c['full_square']]}
def run():
 totals=defaultdict(lambda:defaultdict(lambda:defaultdict(lambda:defaultdict(int))))
 for group,dim,refs in frozen():
  for stage,whole in [('full_raster',True),('actual_dense_roi',False)]:
   a=geometries(*dim,whole)
   for subset,b in refs.items():
    for k,v in assess(a,b).items():totals[group][stage][subset][k]+=v
 return dict(totals)
if __name__=='__main__':print(json.dumps(run(),indent=2))
