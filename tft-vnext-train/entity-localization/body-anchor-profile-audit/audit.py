"""Generated tensor cost / static anchor overlap against prior partial review ledgers."""
import hashlib,json,sys,time
from pathlib import Path
import numpy as np
from PIL import Image
from profiles import PROFILES,expected_count
P=Path(__file__).resolve().parent;E=P.parent
sys.path.insert(0,str(E/'supervised-body-detector-v2'))
sys.path.insert(0,str(E/'body-center-stride-audit'))
from detector import build,backend
from targets import size_bins,neighbor_bins
def sha(raw):return hashlib.sha256(raw).hexdigest()
def profile_geometry():
    torch,tv=backend();torch.set_num_threads(1);torch.manual_seed(0)
    from torchvision.models.detection.anchor_utils import AnchorGenerator
    from torchvision.models.detection.rpn import RPNHead
    m=build(dict(min_size=640,max_size=1280,rpn_pre=1000,rpn_post=300,max_detections=100));m.eval()
    with torch.inference_mode():
        images,_=m.transform([torch.zeros(3,360,640)])
        features=m.backbone(images.tensors)
    features=list(features.values());shapes=[list(f.shape[-2:]) for f in features]
    h,w=images.image_sizes[0];ph,pw=images.tensors.shape[-2:]
    arms={};outputs={};meta={}
    for key,(sizes,ratios) in PROFILES.items():
        generator=AnchorGenerator(sizes,ratios)
        n,a=expected_count(shapes,(sizes,ratios));head=RPNHead(m.backbone.out_channels,a);head.eval()
        with torch.inference_mode():
            anchors=generator(images,features)[0];logits,deltas=head(features)
        if len(anchors)!=n or sum(t.numel() for t in logits)!=n or sum(t.numel() for t in deltas)!=4*n:raise ValueError('generated tensor shape mismatch')
        if key=='original':
            with torch.inference_mode():assert torch.equal(anchors,m.rpn.anchor_generator(images,features)[0])
        outputs[key]=anchors.cpu().numpy()
        meta[key]=dict(sizes=sizes,ratios=ratios,anchors_per_location=a,anchor_count=n,anchor_and_raw_rpn_float32_bytes=36*n,raw_rpn_logits_shapes=[list(z.shape) for z in logits],raw_rpn_delta_shapes=[list(z.shape) for z in deltas],rpn_head_parameters=sum(p.numel() for p in head.parameters()))
        arms[key]=generator,head,[]
    order=list(arms)
    with torch.inference_mode():
        for rep in range(12):
            for key in order[rep%len(order):]+order[:rep%len(order)]:
                gen,head,ms=arms[key];start=time.perf_counter();aa=gen(images,features);logits,deltas=head(features);elapsed=(time.perf_counter()-start)*1000
                if rep>=2:ms.append(elapsed)
        for key,(_,_,ms) in arms.items():meta[key].update(generated_anchor_plus_head_p50_ms=round(float(np.median(ms)),3),generated_anchor_plus_head_p95_ms=round(float(np.percentile(ms,95)),3),timed_calls=len(ms))
    return dict(torch=torch.__version__,torchvision=tv.__version__,transformed_unpadded=[w,h],padded=[pw,ph],feature_shapes_hw=shapes,scope='Generated untrained FPN features fixed, one CPU thread; anchor generation + random RPN head only; no backbone cost, proposal selection/NMS, decode, real imagery, accuracy or end-to-end timing.'),outputs,meta,(w/640,h/360)
def best_ious(boxes,anchors,scale):
    a=np.asarray(boxes,float)*np.tile(scale,2)
    inter=np.maximum(0.,np.minimum(a[:,None,2:],anchors[None,:,2:])-np.maximum(a[:,None,:2],anchors[None,:,:2])).prod(axis=2)
    union=(a[:,2:]-a[:,:2]).prod(1)[:,None]+(anchors[:,2:]-anchors[:,:2]).prod(1)[None,:]-inter
    return (inter/np.maximum(1.,union)).max(axis=1)
def add_subsets(acc,tags,ious):
    for name,mask in tags.items():
        row=acc.setdefault(name,dict(refs=0,iou_ge50=0,iou_ge70=0));row['refs']+=int(mask.sum());row['iou_ge50']+=int((ious[mask]>=.5).sum());row['iou_ge70']+=int((ious[mask]>=.7).sum())
def run():
    for l in (P/'PROTOCOL.lock').read_text().splitlines():
        h,path=l.split(maxsplit=1)
        if sha((P/path).read_bytes())!=h:raise ValueError('lock mismatch '+path)
    model,anchors,meta,scale=profile_geometry()
    corpora={};seen=set()
    for corpus,root in [('arena-skin-review',E.parent),('fresh-board-review',E.parents[1])]:
        rows=json.loads((E/corpus/'private/frozen-reference.json').read_text())['rows'];acc={k:dict(ious=[],subsets={}) for k in anchors}
        for r in rows:
            path=root/r['file'];digest=sha(path.read_bytes())
            if digest!=r['sha256'] or digest in seen:raise ValueError('invalid or duplicate source')
            seen.add(digest)
            with Image.open(path) as im:
                rgb=im.convert('RGB')
                if rgb.size!=(640,360) or not all(sha(rgb.crop(ref['xyxy']).tobytes())==ref['crop_sha256'] for ref in r['refs']):raise ValueError('changed source crop')
            boxes=[ref['xyxy'] for ref in r['refs']];size=size_bins(boxes);crowd=neighbor_bins(boxes)
            tags={k:np.asarray([q==k for q in xs]) for xs in (size,crowd) for k in sorted(set(xs))}
            if corpus=='arena-skin-review':
                tags.update({k:np.asarray([q.get('zone_hint')==k for q in r['refs']]) for k in ('field','bench')});tags.update({k:np.asarray([q.get('qualifier')==k for q in r['refs']]) for k in ('clear','partial')})
            for name,a in anchors.items():
                q=best_ious(boxes,a,scale);rec=acc[name];rec['ious'].extend(q);add_subsets(rec['subsets'],tags,q)
        for a in acc.values():
            values=np.asarray(a.pop('ious'));a.update(refs=len(values),best_iou_ge50=int((values>=.5).sum()),best_iou_ge70=int((values>=.7).sum()),best_iou_median=round(float(np.median(values)),4))
        corpora[corpus]=dict(frames=len(rows),profiles=acc)
    return dict(model=model,profile_cost=meta,corpora=corpora)
if __name__=='__main__':print(json.dumps(run(),indent=2))
