"""Procedural 60-panel independent validation; no source media."""
from pathlib import Path
from PIL import Image,ImageDraw
import sys,numpy as np,json
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'tooltip-header-adaptive'))
from synthetic import scene,cover
from icon_anchor import locate
def run():
    r=np.random.default_rng(523);s={'frames':60,'intact_titles':0,'occluded_titles':0,'total_proposals':0,'noise_proposals':0,'icon_match_count':0}
    for i in range(60):
        im,b,ref=scene(11500+i);x=int(r.integers(12,175));y=int(r.integers(25,125));f=Image.new('RGB',(640,360),(80,105,93));f.paste(im,(x,y));ref={k:[v[0]+x,v[1]+y,v[2]+x,v[3]+y] for k,v in ref.items()}
        if i%2==0:ImageDraw.Draw(f).rectangle((x+3,ref['header_line'][3]+int(r.integers(3,20)),x+im.width-2,y+im.height-1),fill=(114,155,102))
        p=locate(f);s['total_proposals']+=len(p)
        s['occluded_titles' if i%2==0 else 'intact_titles']+=any(cover(q['single_line_bbox_candidate'],ref['header_line'])>=.8 for q in p);s['icon_match_count']+=any(cover(q['icon_bbox_candidate'],ref['header_icon'])>=.8 for q in p)
    for i in range(10):s['noise_proposals']+=len(locate(Image.fromarray(r.integers(0,255,(360,640,3),dtype=np.uint8))))
    return dict(scope='Different 60 generated panels (30 occluded/30 intact) independent of six original development examples; >=80% title and icon containment. Ten random-noise controls. Not real gameplay or identity proof.',result=s)
if __name__=='__main__':print(json.dumps(run(),indent=2))
