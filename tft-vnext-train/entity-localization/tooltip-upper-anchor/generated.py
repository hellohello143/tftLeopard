"""Procedural upper-region stress set. No real artwork."""
from pathlib import Path
import sys,json
import numpy as np
from PIL import Image,ImageDraw
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'tooltip-header-adaptive'))
from synthetic import scene,cover
from upper import locate
def run():
 rng=np.random.default_rng(94521);result=dict(frames=60,partial=30,unoccluded=30,proposals=0,matched_header=0,matched_icon=0,partial_matched_header=0,unoccluded_matched_header=0,negative_frames=10,negative_proposals=0)
 for i in range(60):
    im,b,ref=scene(2000+i);x=int(rng.integers(12,175));y=int(rng.integers(25,125));f=Image.new('RGB',(640,360),(80,105,93));f.paste(im,(x,y));draw=ImageDraw.Draw(f)
    ref={k:[q[0]+x,q[1]+y,q[2]+x,q[3]+y] for k,q in ref.items()}
    if i%2==0:
        bot=ref['header_line'][3]+int(rng.integers(3,20));draw.rectangle((x+3,bot,x+im.width-2,y+im.height-1),fill=(114,155,102))
    rr=locate(f);result['proposals']+=len(rr)
    a=any(cover(q['single_line_bbox_candidate'],ref['header_line'])>=.8 for q in rr);z=any(cover(q['icon_bbox_candidate'],ref['header_icon'])>=.8 for q in rr)
    result['matched_header']+=a;result['matched_icon']+=z;result['partial_matched_header' if i%2==0 else 'unoccluded_matched_header']+=a
 for i in range(10):
    arr=rng.integers(0,255,(360,640,3),dtype=np.uint8);result['negative_proposals']+=len(locate(Image.fromarray(arr)))
 return dict(scope='60 synthetic unrelated UI-like panels and ten random-noise controls. Exact generated geometry; visible upper title/icons checked with ≥80% containment. Not real gameplay performance.',result=result)
if __name__=='__main__':print(json.dumps(run(),indent=2))
