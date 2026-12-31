"""Inspect target representability and existing untrained anchor geometry; no game inference."""
import hashlib,json,sys
from collections import defaultdict
from pathlib import Path
import numpy as np
from PIL import Image
from targets import quantization,size_bins,neighbor_bins
P=Path(__file__).resolve().parent;E=P.parent
sys.path.insert(0,str(E/'supervised-body-detector-v2'))
from detector import build,backend
def sha(raw):return hashlib.sha256(raw).hexdigest()
def anchor_geometry():
    t,tv=backend();t.set_num_threads(1)
    cfg=dict(min_size=640,max_size=1280,rpn_pre=1000,rpn_post=300,max_detections=100)
    m=build(cfg);m.eval()
    with t.inference_mode():
        images,_=m.transform([t.zeros(3,360,640)])
        features=m.backbone(images.tensors)
        anchor=m.rpn.anchor_generator(images,list(features.values()))[0].cpu().numpy()
    h,w=images.image_sizes[0];ph,pw=images.tensors.shape[-2:]
    shapes={k:list(v.shape[-2:]) for k,v in features.items()}
    meta=dict(torch=t.__version__,torchvision=tv.__version__,generated_tensor_only=True,transformed_unpadded=[w,h],padded=[pw,ph],feature_shapes_hw=shapes,padded_lattice_strides_xy={k:[pw//v[1],ph//v[0]] for k,v in shapes.items()},anchor_sizes=m.rpn.anchor_generator.sizes,anchor_aspect_ratios=m.rpn.anchor_generator.aspect_ratios,total_anchors=len(anchor))
    return meta,anchor,(w/640,h/360)
def best_ious(boxes,anchor,scale):
    a=np.asarray(boxes,float)*np.tile(scale,2)
    inter=np.maximum(0.,np.minimum(a[:,None,2:],anchor[None,:,2:])-np.maximum(a[:,None,:2],anchor[None,:,:2])).prod(axis=2)
    union=(a[:,2:]-a[:,:2]).prod(1)[:,None]+(anchor[:,2:]-anchor[:,:2]).prod(1)[None,:]-inter
    return np.max(inter/np.maximum(1.,union),axis=1)
def add_subsets(a,tags,vals):
    for name,mask in tags.items():
        row=a.setdefault(name,dict(references=0,positive=0));row['references']+=int(mask.sum());row['positive']+=int(vals[mask].sum())
def run():
    for l in (P/'PROTOCOL.lock').read_text().splitlines():
        h,path=l.split(maxsplit=1)
        if sha((P/path).read_bytes())!=h:raise ValueError('lock mismatch '+path)
    meta,anchor,scale=anchor_geometry()
    summary={};seen=set()
    for corpus,root in [('arena-skin-review',E.parent),('fresh-board-review',E.parents[1])]:
        rows=json.loads((E/corpus/'private/frozen-reference.json').read_text())['rows']
        stats={};astats=dict(ious=[],subsets50={},subsets70={});allrefs=0
        for r in rows:
            path=root/r['file'];digest=sha(path.read_bytes())
            if digest!=r['sha256'] or digest in seen:raise ValueError('invalid or duplicate source')
            seen.add(digest)
            with Image.open(path) as im:
                rgb=im.convert('RGB')
                if rgb.size!=(640,360) or not all(sha(rgb.crop(ref['xyxy']).tobytes())==ref['crop_sha256'] for ref in r['refs']):raise ValueError('changed source crop')
            boxes=[ref['xyxy'] for ref in r['refs']];allrefs+=len(boxes);size=size_bins(boxes);crowd=neighbor_bins(boxes)
            tags={k:np.asarray([q==k for q in xs]) for xs in (size,crowd) for k in sorted(set(xs))}
            if corpus=='arena-skin-review':
                tags.update({k:np.asarray([q.get('zone_hint')==k for q in r['refs']]) for k in ('field','bench')});tags.update({k:np.asarray([q.get('qualifier')==k for q in r['refs']]) for k in ('clear','partial')})
            for name,stride,s in [(f'native{k}',k,(1.,1.)) for k in (4,8,16,32,64)]+[(f'current_transform{k}',k,scale) for k in (32,64)]:
                q=quantization(boxes,stride,s);a=stats.setdefault(name,dict(cells=0,collision_excess=0,colliding_boxes=0,collision_pairs=0,midpoint_errors=[],offset_max_errors=[],subsets_colliding={}))
                for k in ('cells','collision_excess','colliding_boxes','collision_pairs'):a[k]+=q[k]
                a['midpoint_errors']+=list(q['midpoint_error'])
                if q['offset_max_error'] is not None:a['offset_max_errors'].append(q['offset_max_error'])
                add_subsets(a['subsets_colliding'],tags,q['member'])
            ious=best_ious(boxes,anchor,scale);astats['ious']+=list(ious)
            add_subsets(astats['subsets50'],tags,ious>=.5);add_subsets(astats['subsets70'],tags,ious>=.7)
        for a in stats.values():
            err=a.pop('midpoint_errors');off=a.pop('offset_max_errors');a.update(references=allrefs,midpoint_error_median_px=round(float(np.median(err)),4),midpoint_error_p95_px=round(float(np.percentile(err,95)),4),midpoint_error_max_px=round(float(max(err)),4),midpoint_within8_px=int(sum(x<=8 for x in err)),noncolliding_exact_offset_max_error_px=round(max(off),12) if off else None)
        ious=astats.pop('ious');astats.update(references=allrefs,anchor_best_iou_median=round(float(np.median(ious)),4),anchor_iou_ge50=sum(x>=.5 for x in ious),anchor_iou_ge70=sum(x>=.7 for x in ious))
        # NumPy bool reductions converted before JSON serialization.
        for k in ('anchor_iou_ge50','anchor_iou_ge70'):astats[k]=int(astats[k])
        summary[corpus]=dict(frames=len(rows),center_targets=stats,anchor_geometry=astats)
    return dict(model_geometry=meta,corpora=summary)
if __name__=='__main__':print(json.dumps(run(),indent=2))
