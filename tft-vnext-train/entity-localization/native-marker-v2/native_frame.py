"""Run optional trusted native marker backend; return source-local geometry only."""
import argparse,hashlib,json,sys
from pathlib import Path
import numpy as np
from PIL import Image
from backend import load_v2,F
sys.path.insert(0,str(F));from frame_candidates import E,load,mapping_hints
def run(path,region,parts):
    mod=load_v2(region,parts);m,cut=load(E/'v2/weights.npz')
    with Image.open(path) as im:
        rgb=im.convert('RGB');rows=mod.detect_hybrid(np.asarray(rgb),m,cut)
        return mapping_hints([x['estimated_body_xyxy'] for x in rows],rgb.size,hashlib.sha256(path.read_bytes()).hexdigest())
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('image',type=Path);a.add_argument('--region',type=Path,required=True);a.add_argument('--parts',type=Path,required=True);v=a.parse_args();print(json.dumps(run(v.image,v.region,v.parts),allow_nan=False))
