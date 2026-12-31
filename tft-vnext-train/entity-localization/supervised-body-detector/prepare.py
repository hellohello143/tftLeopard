"""Independent data steward seals source-group splits before trainer access."""
import argparse,hashlib,json,sys
from pathlib import Path
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'body-training-contract'));from contract import validate,coco,VERSION
PARTS=('train','calibration','locked_test')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(p,d):
 with p.open('x') as f:json.dump(d,f,sort_keys=True,indent=2,allow_nan=False);f.write('\n')
def prepare(manifest,root,out):
 doc=json.loads(manifest.read_text());counts=validate(doc,root)
 if not all(counts[k]['frames'] for k in PARTS):raise ValueError('three nonempty source-separated splits required')
 # TorchVision FasterRCNN losses do not honor arbitrary COCO ignore masks; fail closed.
 # Check all three splits before writing anything.
 for k in PARTS:coco(doc,root,k,ignore_aware=False)
 out.mkdir(parents=True,exist_ok=False);s={}
 for k in PARTS:
     subset=dict(version=VERSION,split_policy=doc.get('split_policy','creator_disjoint'),sources=[r for r in doc['sources'] if r['partition']==k])
     p=out/(k+'.json');dump(p,subset)
     g=sum(r['rights']['basis']=='generated_original' for r in subset['sources']);n=len(subset['sources'])
     s[k]=dict(sha256=sha(p),frames=counts[k]['frames'],bodies=counts[k]['body'],negative_frames=counts[k]['negative_frames'],generated_frames=g,authorized_real_frames=n-g)
 r=dict(version='tft-body-sealed-split/1.0',dataset_manifest_sha256=sha(manifest),split_policy=doc.get('split_policy','creator_disjoint'),splits=s,training_backend='torchvision_fasterrcnn_no_ignored_regions',note='Integrity seal, not a rights/license verification or cryptographic signer. Independent data steward retains locked split.')
 dump(out/'receipt.json',r);return r
def load_split(path,receipt,root,part):
 if part not in PARTS:raise ValueError('unsupported split')
 r=json.loads(receipt.read_text());doc=json.loads(path.read_text())
 if r.get('version')!='tft-body-sealed-split/1.0' or r.get('training_backend')!='torchvision_fasterrcnn_no_ignored_regions':raise ValueError('receipt format')
 if sha(path)!=r['splits'][part]['sha256'] or any(z['partition']!=part for z in doc['sources']):raise ValueError('split digest/partition mismatch')
 if doc.get('split_policy','creator_disjoint')!=r['split_policy']:raise ValueError('split policy mismatch')
 co=coco(doc,root,part,ignore_aware=False)
 if len(co['images'])!=r['splits'][part]['frames']:raise ValueError('split frame mismatch')
 g=sum(z['rights']['basis']=='generated_original' for z in doc['sources'])
 if g!=r['splits'][part]['generated_frames'] or len(co['images'])-g!=r['splits'][part]['authorized_real_frames']:raise ValueError('split source basis mismatch')
 return doc,co,r
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('manifest',type=Path);p.add_argument('source_root',type=Path);p.add_argument('out',type=Path);p.add_argument('--allow-private-output',action='store_true');a=p.parse_args()
 if not a.allow_private_output:p.error('private split manifests require explicit opt-in')
 print(json.dumps(prepare(a.manifest,a.source_root,a.out),indent=2))
