"""Generated-only matched processed raster stage timing and exact named tensor payload audit."""
import hashlib,importlib.util,json,math,sys,time
from pathlib import Path
import numpy as np
P=Path(__file__).resolve().parent;E=P.parent
def module(name,folder):
    q=E/folder;sys.path.insert(0,str(q));spec=importlib.util.spec_from_file_location(name,q/'detector.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def bytes_of(t):
    if isinstance(t,dict):return sum(bytes_of(v) for v in t.values())
    if isinstance(t,(list,tuple)):return sum(bytes_of(v) for v in t)
    return t.numel()*t.element_size()
def stage(timing,name,st):
    timing[name]=(time.perf_counter()-st)*1000;return time.perf_counter()
def as_candidates(z,size):
    w,h=size;out=[]
    for box,score,label in zip(z['boxes'].cpu().tolist(),z['scores'].cpu().tolist(),z['labels'].cpu().tolist()):
        if label!=1 or not 0<=score<=1 or not math.isfinite(score) or not all(math.isfinite(y) for y in box):continue
        l,t,r,b=box;bb=[max(0,math.floor(l)),max(0,math.floor(t)),min(w,math.ceil(r)),min(h,math.ceil(b))]
        if bb[0]<bb[2] and bb[1]<bb[3]:out.append(dict(bbox=bb,score=round(float(score),8)))
    return out
def center_stages(m,x,center_mod):
    import torch
    from torch.nn import functional as F
    from center_head import decode
    h,w=x.shape[1:];tim={};begin=time.perf_counter();st=begin
    im=center_mod.input_tensor(m,x);st=stage(tim,'preprocess',st)
    a=m.s4(m.s2(im));b=m.s8(a);c=m.s16_proj(m.s16(b));c=F.interpolate(c,size=b.shape[-2:],mode='bilinear',align_corners=False)
    fused=m.fusion(torch.cat([m.s4_to8(a),m.s8_proj(b),c],1));st=stage(tim,'backbone_and_fusion',st)
    z=dict(center_logits=m.center(fused),offset_logits=m.offset(fused),log_size=m.size(fused));st=stage(tim,'output_head',st)
    out=decode(z,h,w,m.max_detections);stage(tim,'peak_filter_and_decode_no_nms',st);tim['total']=(time.perf_counter()-begin)*1000
    payload=dict(processed_input_hw=list(im.shape[-2:]),input_bytes=bytes_of(im),emitted_feature_bytes=bytes_of(fused),raw_head_bytes=bytes_of(z),anchor_bytes=0,proposal_bytes=0,roi_logits_regression_bytes=0,proposal_count=None,candidate_count=len(out))
    return out,tim,payload
def anchor_stages(m,x):
    from torchvision.models.detection.rpn import concat_box_prediction_layers
    h,w=x.shape[1:];tim={};begin=time.perf_counter();st=begin
    images,_=m.transform([x]);st=stage(tim,'preprocess',st)
    features=m.backbone(images.tensors);st=stage(tim,'backbone',st)
    obj,bbox=m.rpn.head(list(features.values()));st=stage(tim,'rpn_head',st)
    anchors=m.rpn.anchor_generator(images,list(features.values()));per=[o[0].numel() for o in obj];o,d=concat_box_prediction_layers(obj,bbox);decoded=m.rpn.box_coder.decode(d.detach(),anchors).view(len(anchors),-1,4);st=stage(tim,'anchor_grid_and_rpn_decode',st)
    proposals,scores=m.rpn.filter_proposals(decoded,o,images.image_sizes,per);st=stage(tim,'rpn_filter_and_nms',st)
    roi=m.roi_heads.box_roi_pool(features,proposals,images.image_sizes);roi=m.roi_heads.box_head(roi);cl,reg=m.roi_heads.box_predictor(roi);st=stage(tim,'roi_pool_and_head',st)
    boxes,ss,labels=m.roi_heads.postprocess_detections(cl,reg,proposals,images.image_sizes);z=dict(boxes=boxes[0],scores=ss[0],labels=labels[0]);st=stage(tim,'roi_filter_and_nms',st)
    z=m.transform.postprocess([z],images.image_sizes,[(h,w)])[0];out=as_candidates(z,[w,h]);stage(tim,'native_output_format',st);tim['total']=(time.perf_counter()-begin)*1000
    payload=dict(processed_input_hw=list(images.tensors.shape[-2:]),input_bytes=bytes_of(images.tensors),emitted_feature_bytes=bytes_of(features),raw_head_bytes=bytes_of(obj)+bytes_of(bbox),anchor_bytes=bytes_of(anchors),proposal_bytes=bytes_of(proposals),roi_logits_regression_bytes=bytes_of(cl)+bytes_of(reg),proposal_count=sum(len(a) for a in proposals),candidate_count=len(out))
    return out,tim,payload
def run():
    for line in (P/'DEPENDENCIES.lock').read_text().splitlines():
        h,path=line.split(maxsplit=1)
        if hashlib.sha256((P/path).read_bytes()).hexdigest()!=h:raise ValueError('dependency/protocol hash mismatch')
    cm=module('center_reference','supervised-center-head');torch,tv=cm.backend();torch.set_num_threads(1)
    am=module('anchor_reference','supervised-body-anchor-ablation')
    models={}
    torch.manual_seed(20261231);models['center']=cm.build(dict(max_source_side=1280,max_detections=100)).eval()
    for k in ('original','compact_level_half_octave'):
        torch.manual_seed(20261231);models[k]=am.build(dict(anchor_profile=k,min_size=640,max_size=1280,rpn_pre=1000,rpn_post=300,max_detections=100)).eval()
    order=list(models);report={}
    with torch.inference_mode():
        for w,h,mode in ((1152,640,'matched_processed'),(640,360,'native_default')):
            gen=torch.Generator().manual_seed(w+h);x=torch.rand(3,h,w,generator=gen)
            expected={};payloads={};times={k:[] for k in models}
            for k,m in models.items():
                out,_,pay=center_stages(m,x,cm) if k=='center' else anchor_stages(m,x)
                baseline=cm.prediction(torch,m,x,[w,h],'cpu') if k=='center' else am.prediction(torch,m,x,[w,h],'cpu')
                if out!=baseline:raise ValueError('staged candidate path differs '+k)
                expected[k]=out;payloads[k]=pay
            if mode=='matched_processed' and any(v['processed_input_hw']!=[h,w] for v in payloads.values()):raise ValueError('matched processed raster invalid')
            for rep in range(7):
                for k in order[rep%3:]+order[:rep%3]:
                    out,t,pay=center_stages(models[k],x,cm) if k=='center' else anchor_stages(models[k],x)
                    if expected[k]!=out or pay!=payloads[k]:raise ValueError('non-repeatable generated outputs')
                    if rep>=2:times[k].append(t)
            result={}
            for k,m in models.items():
                tt=times[k];p=payloads[k];result[k]={**p,'parameters':sum(a.numel() for a in m.parameters()),'parameter_bytes':sum(bytes_of(a) for a in m.parameters()),'exact_staged_candidate_parity':True,'timed_calls':len(tt),'timing_ms':{name:{'p50':round(float(np.median([t[name] for t in tt])),3),'max':round(float(max(t[name] for t in tt)),3)} for name in tt[0]}}
            report[mode]=dict(native_hw=[h,w],models=result)
    return dict(torch=torch.__version__,torchvision=tv.__version__,cpu_threads=1,weights='fresh random seeded',scope='Generated deterministic uniform RGB noise only. Two warmup and five timed calls per arm. Exact staged outputs checked vs normal candidate path. No real gameplay, training, accuracy, file decode, SHA, OCR, identity. Raw named tensor bytes only; no RSS/peak allocator claim.',modes=report)
if __name__=='__main__':print(json.dumps(run(),indent=2))
