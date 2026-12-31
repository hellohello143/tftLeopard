"""Independent data steward seals source-group splits before trainer access."""
import argparse,hashlib,json,sys
from pathlib import Path
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'body-training-contract-v2'));from contract import validate,coco,VERSION,read_bounded,file_under,source_image
PARTS=('train','calibration','locked_test')
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def read_json(path,expected=None):
 raw=read_bounded(path,64*1024*1024);digest=hashlib.sha256(raw).hexdigest()
 if expected is not None and digest!=expected:raise ValueError('sealed JSON bytes mismatch')
 return json.loads(raw),digest
def dump(p,d):
 with p.open('x') as f:json.dump(d,f,sort_keys=True,indent=2,allow_nan=False);f.write('\n')
def prepare(manifest,root,out):
 doc,source_manifest_sha=read_json(manifest);counts=validate(doc,root)
 if not all(counts[k]['frames'] and counts[k]['body'] and counts[k]['negative_frames'] for k in PARTS):raise ValueError('each split needs reviewed visible bodies and genuine verified-empty negatives')
 supervised=[r for r in doc['sources'] if r['partition'] in PARTS]
 actual=[r for r in supervised if r['rights']['basis']!='generated_original']
 dataset_scope='generated_only' if not actual else 'authorized_real_evaluation'
 if actual:
    for part in ('calibration','locked_test'):
       if any(r['rights']['basis']=='generated_original' for r in supervised if r['partition']==part):raise ValueError('real evaluation splits require authorized real sources only')
    real_train=[r for r in actual if r['partition']=='train']
    if not any(r['bodies'] for r in real_train) or not any(r['verified_empty_actor_region'] for r in real_train):raise ValueError('real training split requires real body-positive and verified-empty sources')
 # TorchVision FasterRCNN losses do not honor arbitrary COCO ignore masks; fail closed.
 # Check all three splits before writing anything.
 for k in PARTS:coco(doc,root,k,ignore_aware=False)
 out.mkdir(parents=True,exist_ok=False);s={}
 for k in PARTS:
     subset=dict(version=VERSION,split_policy=doc.get('split_policy','creator_disjoint'),sources=[r for r in doc['sources'] if r['partition']==k])
     p=out/(k+'.json');dump(p,subset)
     g=sum(r['rights']['basis']=='generated_original' for r in subset['sources']);n=len(subset['sources'])
     s[k]=dict(sha256=sha(p),frames=counts[k]['frames'],bodies=counts[k]['body'],negative_frames=counts[k]['negative_frames'],generated_frames=g,authorized_real_frames=n-g)
 r=dict(version='tft-body-sealed-split/2.0',dataset_manifest_sha256=source_manifest_sha,dataset_scope=dataset_scope,split_policy=doc.get('split_policy','creator_disjoint'),splits=s,training_backend='torchvision_fasterrcnn_no_ignored_regions',note='Integrity seal, not a rights/license verification or cryptographic signer. Independent data steward retains locked split.')
 dump(out/'receipt.json',r);return r
def load_split(path,receipt,root,part,expected_receipt_sha):
 if part not in PARTS:raise ValueError('unsupported split')
 if not expected_receipt_sha:raise ValueError('pinned data-steward receipt SHA required')
 r,rd=read_json(receipt,expected_receipt_sha)
 if r.get('version')!='tft-body-sealed-split/2.0' or r.get('dataset_scope') not in ('generated_only','authorized_real_evaluation') or r.get('training_backend')!='torchvision_fasterrcnn_no_ignored_regions':raise ValueError('receipt format')
 doc,sd=read_json(path,r['splits'][part]['sha256'])
 if sd!=r['splits'][part]['sha256'] or any(z['partition']!=part for z in doc['sources']):raise ValueError('split digest/partition mismatch')
 if doc.get('split_policy','creator_disjoint')!=r['split_policy']:raise ValueError('split policy mismatch')
 co=coco(doc,root,part,ignore_aware=False)
 if len(co['images'])!=r['splits'][part]['frames']:raise ValueError('split frame mismatch')
 g=sum(z['rights']['basis']=='generated_original' for z in doc['sources'])
 if g!=r['splits'][part]['generated_frames'] or len(co['images'])-g!=r['splits'][part]['authorized_real_frames']:raise ValueError('split source basis mismatch')
 if r['dataset_scope']=='generated_only' and g!=len(co['images']):raise ValueError('generated scope mismatch')
 if r['dataset_scope']=='authorized_real_evaluation' and part!='train' and g:raise ValueError('real evaluation cannot contain generated images')
 return doc,co,r,rd,sd
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('manifest',type=Path);p.add_argument('source_root',type=Path);p.add_argument('out',type=Path);p.add_argument('--allow-private-output',action='store_true');a=p.parse_args()
 if not a.allow_private_output:p.error('private split manifests require explicit opt-in')
 print(json.dumps(prepare(a.manifest,a.source_root,a.out),indent=2))
