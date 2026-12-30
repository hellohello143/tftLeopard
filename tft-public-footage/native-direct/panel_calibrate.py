"""Calibrate deterministic panel structure thresholds on older historical manual scene labels only."""
import json,hashlib,collections,time
from pathlib import Path
from PIL import Image
import numpy as np
from geometry import panel_candidates
P=Path(__file__).resolve().parent;RF=P.parent/'rf100-real-training';SC=P.parent/'scene-router/private'
def main():
    m=json.loads((RF/'manifest.json').read_text());labels=json.loads((SC/'manual-train-cal-scenes.json').read_text());data=[]
    for r in m:
        if r['split'] not in ('train','calibration'):continue
        q=RF/'private'/r['local_name'];assert hashlib.sha256(q.read_bytes()).hexdigest()==r['image_sha256_from_lfs'];im=Image.open(q).convert('RGB').resize((1280,720),Image.Resampling.BILINEAR);z=panel_candidates(im)[0];data.append((r['split'],labels[r['split']][r['local_name']]=='board_shop',z))
    cal=[(y,z) for s,y,z in data if s=='calibration'];train=[(y,z) for s,y,z in data if s=='train'];# choose simple rule with ≥.5 panel signal and threshold zero train+cal negatives
    grid=[]
    for score in np.arange(.45,.96,.025):
        for dark in (.3,.4,.5,.6,.7):
            for div in (.04,.06,.08,.10):
                def accept(z):return z['score']>=score and z['rail_dark']>=dark and z['divider_mean']>=div
                bad=sum(accept(z) and not y for y,z in train+cal);goodc=sum(accept(z) and y for y,z in cal);goodt=sum(accept(z) and y for y,z in train);grid.append((bad,-goodc,-goodt,float(score),dark,div))
    z=min(grid);cfg={'score_threshold':z[3],'rail_dark_threshold':z[4],'divider_mean_threshold':z[5],'train_positive_eligible':-z[2],'cal_positive_eligible':-z[1],'combined_train_cal_negative_eligible':z[0],'scope':'deterministic shop structure thresholds calibrated on historical coarse manual scenes only; no modern images or heldout data; no model params or image templates','train_scene_count':len(train),'cal_scene_count':len(cal)};q=P/'private/panel-policy.json';q.write_text(json.dumps(cfg,indent=2,default=lambda x:x.item() if isinstance(x,np.generic) else x)+'\n');print(cfg,hashlib.sha256(q.read_bytes()).hexdigest())
if __name__=='__main__':main()
