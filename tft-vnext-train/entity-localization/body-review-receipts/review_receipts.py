"""Private source-bound exhaustive body annotation; no permission or identity automation."""
import argparse
import copy
import hashlib
import json
import sys
import unicodedata
from pathlib import Path

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'body-training-contract-v2'))
import contract
VERSION='tft-body-independent-review/1.0'
RECEIPT='tft-body-pair-adjudication/1.0'
FIELDS={'scene','coverage','review_region','verified_empty_actor_region','bodies','ignore_regions'}

def sha(raw):return hashlib.sha256(raw).hexdigest()
def require(ok,msg):
    if not ok:raise ValueError(msg)
def no_repeats(pairs):
    d={}
    for k,v in pairs:
        require(k not in d,'duplicate JSON key')
        d[k]=v
    return d
def read(path):
    raw=contract.read_bounded(path,64*1024*1024)
    def bad(s):raise ValueError('nonfinite JSON')
    return json.loads(raw,object_pairs_hook=no_repeats,parse_constant=bad),sha(raw)
def encoded(doc):
    return (json.dumps(doc,indent=2,sort_keys=True,allow_nan=False)+'\n').encode()
def key(name):
    require(type(name) is str and 0<len(name.strip())<=100,'reviewer name required')
    normalized=' '.join(unicodedata.normalize('NFKC',name).casefold().split())
    require(bool(normalized),'reviewer name required')
    return normalized
def source(doc,id):
    require(doc.get('version')==contract.VERSION and type(doc.get('sources')) is list,'body v2 intake required')
    rows=[r for r in doc['sources'] if r.get('id')==id]
    require(len(rows)==1,'source ID absent or ambiguous')
    return rows[0]

def verified_source(root,row):
    _,im,digest=contract.source_image(contract.file_under(root,row['file']),row['sha256'])
    require(list(im.size)==row['frame_size'],'source dimensions mismatch')
    return digest,im.size

def geometry(d):
    require(type(d) is dict and set(d)==FIELDS,'strict body geometry fields required')
    for field,allowed in [('bodies',{'bbox_xyxy_px','kind','visibility','zone_hint','neutral_evidence_note','identity','owner','cell'}),
                          ('ignore_regions',{'bbox_xyxy_px','reason'})]:
        require(type(d[field]) is list,'geometry list required')
        boxes=[]
        for b in d[field]:
            require(type(b) is dict and set(b)<=allowed,'unexpected box fields')
            require(type(b.get('bbox_xyxy_px')) is list and all(type(x) is int for x in b['bbox_xyxy_px']),'native integer box required')
            t=tuple(b['bbox_xyxy_px']);require(t not in boxes,'duplicate exact rectangle');boxes.append(t)
            if field=='bodies':
                require({'bbox_xyxy_px','kind','visibility','zone_hint'}<=set(b),'body fields incomplete')
                require(all(b.get(k) is None for k in ('identity','owner','cell')),'body identity is not a geometry label')
    require(type(d['verified_empty_actor_region']) is bool,'empty assertion must be explicit boolean')
    return copy.deepcopy(d)

def check_geometry(d,row,root,reviewer):
    d=geometry(d);digest,size=verified_source(root,row)
    # V2 validates source and per-field conventions; diagnostic partition deliberately
    # prevents permission edits/automatic admission while inspecting independent labels.
    temp=copy.deepcopy(row);temp.update(d);temp.update(partition='diagnostic_only',reviewers=[reviewer],review_status='single_reviewed')
    contract.validate(dict(version=contract.VERSION,sources=[temp]),root)
    return d,digest,list(size)

def template(doc,root,id):
    row=source(doc,id);_,size=verified_source(root,row)
    return dict(scene='unknown',coverage='partial_diagnostic',review_region=[0,0,*size],
                verified_empty_actor_region=False,bodies=[],ignore_regions=[])

def create_record(doc,docsha,root,id,reviewer,draft):
    key(reviewer);row=source(doc,id);d,h,size=check_geometry(draft,row,root,reviewer)
    return dict(version=VERSION,intake_sha256=docsha,source_id=id,source_sha256=h,frame_size=size,
                reviewer=reviewer,review=d)

def reread(doc,docsha,root,path):
    d,ds=read(path)
    require(type(d)is dict and set(d)=={'version','intake_sha256','source_id','source_sha256','frame_size','reviewer','review'},'review envelope mismatch')
    require(d.get('version')==VERSION and d.get('intake_sha256')==docsha,'review/intake digest mismatch')
    q=create_record(doc,docsha,root,d['source_id'],d['reviewer'],d['review'])
    require(q==d,'review/source binding mismatch')
    return d,ds
def iou(a,b):
    n=max(0,min(a[2],b[2])-max(a[0],b[0]))*max(0,min(a[3],b[3])-max(a[1],b[1]))
    return n/((a[2]-a[0])*(a[3]-a[1])+(b[2]-b[0])*(b[3]-b[1])-n)
def consensus(a,b):
    # Full-frame exhaustive or blocked. The old trainer cannot handle ignores.
    for f in ('scene','coverage','review_region','verified_empty_actor_region'):
        require(a[f]==b[f],f'independent review disagreement: {f}')
    require(a['coverage']=='exhaustive_visible','partial review cannot certify supervised scope')
    require(not a['ignore_regions'] and not b['ignore_regions'],'ambiguous/ignored region cannot certify full-frame training')
    aa,bb=a['bodies'],b['bodies']
    require(len(aa)==len(bb),'independent review body count disagreement')
    options=[[j for j,y in enumerate(bb) if iou(x['bbox_xyxy_px'],y['bbox_xyxy_px'])>=.5] for x in aa]
    require(all(len(js)==1 for js in options),'unmatched or ambiguous body correspondence')
    js=[v[0] for v in options]
    require(len(set(js))==len(bb),'ambiguous inverse body correspondence')
    for i,j in enumerate(js):
        x,y=aa[i],bb[j]
        require(all(x[k]==y[k] for k in ('kind','visibility','zone_hint')),'body label disagreement')
    return js

def pair(doc,docsha,root,left,right,adjudicator):
    a,ha=reread(doc,docsha,root,left);b,hb=reread(doc,docsha,root,right)
    names=[key(v) for v in (a['reviewer'],b['reviewer'],adjudicator)]
    require(len(set(names))==3,'two reviewers and a different adjudicator required')
    require(a['source_id']==b['source_id'],'review source mismatch')
    row=source(doc,a['source_id'])
    require(a['review']['review_region']==[0,0,*row['frame_size']],'whole native source review required')
    js=consensus(a['review'],b['review'])
    output=copy.deepcopy(row);output.update(a['review'])
    # Explicit nulls satisfy original trainer contract, while no inference is added.
    for box in output['bodies']:
        for k in ('identity','owner','cell'):box[k]=None
    output.update(reviewers=[a['reviewer'],b['reviewer']],review_status='adjudicated')
    proof=dict(source_id=a['source_id'],source_sha256=a['source_sha256'],review_sha256=[ha,hb],
               reviewers=output['reviewers'],adjudicator=adjudicator,
               empty=output['verified_empty_actor_region'],body_count=len(js),
               paired_indices=[[i,j] for i,j in enumerate(js)],selected_geometry='left_review_exact_native_boxes',
               rights_unchanged=True)
    return output,proof

def merge(doc,docsha,root,pairs,adjudicator):
    ids=[r['id'] for r in doc['sources']]
    require(ids and len(set(ids))==len(ids),'intake IDs not unique')
    results={};proofs={}
    for left,right in pairs:
        row,proof=pair(doc,docsha,root,left,right,adjudicator);i=row['id']
        require(i not in results,'duplicate review pair for source')
        results[i]=row;proofs[i]=proof
    require(set(results)==set(ids),'every intake row must have one independent review pair')
    out=copy.deepcopy(doc);out['sources']=[results[i] for i in ids]
    receipt=dict(version=RECEIPT,intake_sha256=docsha,reviewed_manifest_sha256=sha(encoded(out)),
                 sources=[proofs[i] for i in ids],scope='caller-attested independent geometry only; no authorization or identity claims')
    return out,receipt

def exclusive(path,data):
    with path.open('xb') as f:f.write(encoded(data))

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('intake_manifest',type=Path);p.add_argument('source_root',type=Path)
    subs=p.add_subparsers(dest='command',required=True)
    tmpl=subs.add_parser('template');tmpl.add_argument('source_id');tmpl.add_argument('output',type=Path)
    rec=subs.add_parser('record');rec.add_argument('source_id');rec.add_argument('reviewer');rec.add_argument('draft_geometry',type=Path);rec.add_argument('output',type=Path)
    combine=subs.add_parser('merge');combine.add_argument('--pair',type=Path,nargs=2,action='append',required=True);combine.add_argument('--adjudicator',required=True);combine.add_argument('--confirm-independent-review-and-adjudication',action='store_true');combine.add_argument('output',type=Path);combine.add_argument('receipt',type=Path)
    a=p.parse_args();d,h=read(a.intake_manifest)
    if a.command=='template':
        exclusive(a.output,template(d,a.source_root,a.source_id));print('Unreviewed private template saved; no empty or training claim.')
    elif a.command=='record':
        geom,_=read(a.draft_geometry);exclusive(a.output,create_record(d,h,a.source_root,a.source_id,a.reviewer,geom));print('Private independent review saved; no training permission added.')
    else:
        if not a.confirm_independent_review_and_adjudication:p.error('explicit adjudicator review attestation required')
        require(a.output.resolve()!=a.receipt.resolve() and not a.output.exists() and not a.receipt.exists(),'distinct unused outputs required')
        out,proof=merge(d,h,a.source_root,a.pair,a.adjudicator);exclusive(a.output,out);exclusive(a.receipt,proof);print('Private reviewed geometry saved; original rights and grouping unchanged. Verify with v2 intake before use.')
if __name__=='__main__':main()
