"""Generated target representability and raw tensor resources. No inference GT or accuracy."""
import hashlib,json,sys
from pathlib import Path
import numpy as np
from detector import backend,build
torch,_=backend();torch.set_num_threads(1)
from multislot_head import targets,decode,pad_input
from center_head import targets as v1targets,CenterHead
P=Path(__file__).resolve().parent;sys.path.insert(0,str(P.parent/'training-assignment-coverage'))
from cases import CASES
def evaluate(fn,boxes):
    try:q=fn(boxes,360,640,46,80);return dict(accepted=True,encoded_positives=int(q['heatmap'].sum()),positive_target_dropped=False)
    except ValueError as e:return dict(accepted=False,encoded_positives=0,reason=str(e),positive_target_dropped=False)
def run():
    for row in (P/'DEPENDENCIES.lock').read_text().splitlines():
        h,path=row.split(maxsplit=1)
        if hashlib.sha256((P/path).read_bytes()).hexdigest()!=h:raise ValueError('dependency mismatch')
    out={}
    for k,boxes in CASES.items():
        out[k]=dict(explicit_generated_targets=len(boxes),v1=evaluate(v1targets,boxes),four_slot=evaluate(targets,boxes))
    overflow=[[96+x,96+y,97+x,97+y] for y in (0,2) for x in (0,2,4)]
    out['six_slot_overflow']=dict(explicit_generated_targets=len(overflow),v1=evaluate(v1targets,overflow),four_slot=evaluate(targets,overflow))
    x=torch.zeros(3,360,640);torch.manual_seed(1);models={'v1':CenterHead().eval(),'four_slot':build(dict(max_source_side=1280,max_detections=100)).eval()}
    shapes={}
    with torch.inference_mode():
        for k,m in models.items():
            v=m(pad_input(x));shapes[k]=dict(params=sum(p.numel() for p in m.parameters()),raw_output_shapes={x:list(q.shape) for x,q in v.items()},raw_output_bytes=sum(q.numel()*q.element_size() for q in v.values()))
    return dict(scope='Prior fixed artificial stress geometry and one generated zero tensor; target representability only, no inference ground truth or learned model accuracy. Subpixel and identical rectangle cases nonadmissible source controls.',generated_cases=out,generated_resource=shapes)
if __name__=='__main__':print(json.dumps(run(),indent=2))
