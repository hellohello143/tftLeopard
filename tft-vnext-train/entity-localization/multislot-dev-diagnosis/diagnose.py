"""Generated train/calibration only. Trace slot identity of immutable raw decoder."""
import argparse,json,math,sys
from collections import Counter
from pathlib import Path
import numpy as np
from scipy.optimize import linear_sum_assignment
P=Path(__file__).resolve().parent;E=P.parent
sys.path.insert(0,str(E/'supervised-center-multislot'))
from detector import backend,load_model,read_tensor,input_tensor
from prepare import sha,load_split,read_json,file_under
torch,_=backend()
from multislot_head import decode,targets
from torch.nn import functional as F
def trace_decode(outputs,h,w,cap=100,min_score=.001,peak=False):
    score=outputs['center_logits'][0].sigmoid().detach().cpu();k,fh,fw=score.shape
    if k!=4 or (fh,fw)!=((h+15)//16*2,(w+15)//16*2):raise ValueError('invalid slot output geometry')
    valid=torch.zeros_like(score,dtype=torch.bool);valid[:,:((h+7)//8),:((w+7)//8)]=True
    usable=valid&(score>=min_score)
    if peak:
        q=score.masked_fill(~valid,-1.)
        usable&=q==F.max_pool2d(q[None],3,1,1)[0]
    flat=torch.nonzero(usable.reshape(-1),as_tuple=False).flatten();order=torch.argsort(score.reshape(-1)[flat],descending=True,stable=True);flat=flat[order].tolist()
    off=outputs['offset_logits'][0].sigmoid().detach().cpu();sizes=outputs['log_size'][0].detach().cpu().clamp(-6,8).exp()*8;out=[]
    for i in flat:
        k,yx=divmod(i,fh*fw);y,x=divmod(yx,fw);cx=(x+float(off[k,0,y,x]))*8;cy=(y+float(off[k,1,y,x]))*8;bw,bh=map(float,sizes[k,:,y,x])
        if not all(math.isfinite(v) for v in (cx,cy,bw,bh)) or not(0<=cx<w and 0<=cy<h):continue
        bb=[max(0,math.floor(cx-bw/2)),max(0,math.floor(cy-bh/2)),min(w,math.ceil(cx+bw/2)),min(h,math.ceil(cy+bh/2))]
        if bb[0]<bb[2] and bb[1]<bb[3]:out.append(dict(bbox=bb,score=round(float(score[k,y,x]),8),slot=k,grid=[x,y]))
        if len(out)>=cap:break
    return out
def quality(a,b):
    a=np.asarray(a,float).reshape(-1,4);b=np.asarray(b,float).reshape(-1,4)
    inter=np.maximum(0.,np.minimum(a[:,None,2:],b[None,:,2:])-np.maximum(a[:,None,:2],b[None,:,:2])).prod(2)
    union=(a[:,2:]-a[:,:2]).prod(1)[:,None]+(b[:,2:]-b[:,:2]).prod(1)[None,:]-inter
    return inter/np.maximum(union,1e-12)
def summarize(candidates,refs):
    q=quality([z['bbox'] for z in candidates],refs);good=q>=.5;hit=set()
    if good.size:
        i,j=linear_sum_assignment(good*(min(good.shape)+1+q),maximize=True);hit={int(x) for x,y in zip(i,j) if good[x,y]}
    res={str(k):Counter() for k in range(4)}
    for i,z in enumerate(candidates):
        s=res[str(z['slot'])];s['candidates']+=1
        if i in hit:s['tp']+=1;continue
        s['fp']+=1
        if q.shape[1] and q[i].max()>=.5:s['duplicate_like_overlap']+=1
        elif q.shape[1] and q[i].max()>0:s['partial_geometry_overlap']+=1
        else:s['no_box_overlap']+=1
    return dict(tp=len(hit),fp=len(candidates)-len(hit),fn=len(refs)-len(hit)),res
def run(root,include_peak=False):
    result={}
    for cohort in ('common','crowd'):
        base=root/cohort;sp=base/'splits';src=base/'sources';folder=base/'v2/model';md=sha(folder/'metadata.json')
        t,m,meta=load_model(folder,'cpu',2,md);assert meta['dataset_scope']=='generated_only'
        cal,cd=read_json(base/'v2/calibration.json');assert cal['model_metadata_sha256']==md;cut=cal['selected_threshold']
        for part in ('train','calibration'):
            doc,co,rec,rd,sd=load_split(sp/(part+'.json'),sp/'receipt.json',src,part,meta['split_receipt_sha256'])
            stats={k:Counter() for k in ('raw','sealed')};slot={k:{str(s):Counter() for s in range(4)} for k in stats};focal=np.zeros((4,2));pos=np.zeros(4,int);neg=np.zeros(4,int)
            if include_peak:
                for k in ('peak_raw','peak_sealed'):stats[k]=Counter();slot[k]={str(s):Counter() for s in range(4)}
            with t.inference_mode():
                for r in doc['sources']:
                    refs=[q['bbox_xyxy_px'] for q in r['bodies']];x,size,_=read_tensor(file_under(src,r['file']),r['sha256'],t);w,h=size;out=m(input_tensor(m,x))
                    cand=trace_decode(out,h,w);assert [{k:z[k] for k in ('bbox','score')} for z in cand]==decode(out,h,w,100)
                    arms={'raw':cand,'sealed':[z for z in cand if z['score']>=cut]}
                    if include_peak:
                        p=trace_decode(out,h,w,peak=True);arms.update(peak_raw=p,peak_sealed=[z for z in p if z['score']>=cut])
                    for name,v in arms.items():
                        a,b=summarize(v,refs);stats[name].update(a)
                        for k,c in b.items():slot[name][k].update(c)
                    fh,fw=out['center_logits'].shape[-2:];q=targets(refs,h,w,fh,fw);y=q['heatmap'];valid=q['valid'];p=out['center_logits'][0].sigmoid();positive=y.bool()
                    loss=F.binary_cross_entropy_with_logits(out['center_logits'][0],y,reduction='none')*torch.where(positive,(1-p)**2,p**2)
                    for s in range(4):
                        pp=valid[s]&positive[s];nn=valid[s]&~positive[s]
                        pos[s]+=int(pp.sum());neg[s]+=int(nn.sum());focal[s,0]+=float(loss[s][pp].sum());focal[s,1]+=float(loss[s][nn].sum())
            result[f'{cohort}/{part}']=dict(frames=len(doc['sources']),sealed_threshold=cut,counts={k:dict(v) for k,v in stats.items()},slots={a:{k:dict(c) for k,c in v.items()} for a,v in slot.items()},slot_target_positive_counts=pos.tolist(),slot_target_negative_counts=neg.tolist(),focal_unnormalized_positive_negative_sums=focal.tolist())
    return dict(scope='Generated train/calibration only; no prior locked split opened. Slot trace exact parity with current V2 raw decoder; per-slot candidate cardinality diagnostics, not gameplay or score calibration claims.',data=result)
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('private_root',type=Path);a.add_argument('--include-peak-dev',action='store_true');q=a.parse_args();print(json.dumps(run(q.private_root,q.include_peak_dev),indent=2))
