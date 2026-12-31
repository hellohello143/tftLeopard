"""Generated-only software resource diagnostic. Architectures/resolutions differ."""
import importlib.util,json,sys,time
from pathlib import Path
import numpy as np
from detector import backend,build,prediction,input_tensor
P=Path(__file__).resolve().parent
def run():
    torch,tv=backend();torch.set_num_threads(1);torch.manual_seed(0)
    q=P.parent/'supervised-body-anchor-ablation';sys.path.insert(0,str(q))
    spec=importlib.util.spec_from_file_location('anchor_ablation_reference',q/'detector.py');ref=importlib.util.module_from_spec(spec);spec.loader.exec_module(ref)
    x=torch.zeros(3,360,640);models={};result={}
    center=build(dict(max_source_side=1280,max_detections=100)).eval();models['center_stride8']=center
    for k in ('original','compact_level_half_octave'):
        models[k]=ref.build(dict(anchor_profile=k,min_size=640,max_size=1280,rpn_pre=1000,rpn_post=300,max_detections=100)).eval()
    with torch.inference_mode():
        for k,m in models.items():
            r={'params':sum(p.numel() for p in m.parameters())}
            if k=='center_stride8':
                t=input_tensor(m,x);o=m(t);r.update(model_input_hw=list(t.shape[-2:]),raw_output_shapes={k:list(v.shape) for k,v in o.items()},raw_head_float32_bytes=sum(v.numel()*v.element_size() for v in o.values()))
            else:
                t,_=m.transform([x]);f=m.backbone(t.tensors);a,b=m.rpn.head(list(f.values()))
                r.update(model_input_hw=list(t.tensors.shape[-2:]),raw_output_shapes={'objectness':[list(v.shape) for v in a],'box_delta':[list(v.shape) for v in b]},raw_head_float32_bytes=sum(v.numel()*v.element_size() for v in a+b))
            result[k]=r
        times={k:[] for k in models};order=list(models)
        for rep in range(5):
            for k in order[rep%3:]+order[:rep%3]:
                t=time.perf_counter()
                if k=='center_stride8':prediction(torch,models[k],x,[640,360],'cpu')
                else:ref.prediction(torch,models[k],x,[640,360],'cpu')
                if rep>=2:times[k].append((time.perf_counter()-t)*1000)
        for k,t in times.items():result[k].update(calls=len(t),generated_candidate_path_p50_ms=round(float(np.median(t)),3),generated_candidate_path_max_ms=round(float(max(t)),3))
    return dict(scope='One 640x360 generated zero tensor; fresh random parameters; CPU one thread; 2 warmup then 3 timed calls each, interleaved. Timing includes tensor preprocessing, architecture forward, candidate postprocess (proposal/NMS path for anchors, heatmap peak decode for center); no file decode, SHA/OCR/identity; not directly comparable for accuracy, input resampling or architecture. Raw head bytes only, not peak memory.',torch=torch.__version__,torchvision=tv.__version__,models=result)
if __name__=='__main__':print(json.dumps(run(),indent=2))
