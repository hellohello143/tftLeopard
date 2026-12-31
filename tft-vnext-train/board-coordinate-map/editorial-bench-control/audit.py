"""A private-files replay; write only aggregate counts. No frame data is exported."""
import argparse, collections, hashlib, json, sys
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
BOARD = HERE.parent
SRC = BOARD.parent / "modern-global-acquisition"
sys.path[:0] = [str(BOARD), str(BOARD/"visible-grid")]
from board_coordinates import polygon_margin
from detect_visible_grid import read_image, detect
MANUAL_SHA = "1b51fdbbdf67d1a7017e3ef6ed6dce3c7ff9dcda50ccb739d3657f77687b9266"
BODIES_SHA = "fd2c1722b67c7e9464e72d5ca9f90e408b715d008f41fc54e55a088bf6ea0988"
MANIFEST_SHA = "081ecb0d13a776409b6fde0486f09b32e8f9556c73173ef015e222475cce7af8"

def read_pin(path, want):
    blob=path.read_bytes()
    if hashlib.sha256(blob).hexdigest()!=want:
        raise ValueError("source version mismatch")
    return json.loads(blob)

def interpolate_edges(first, last, n=9):
    if n<2: raise ValueError("need endpoints")
    return np.stack([(1-t)*first+t*last for t in np.linspace(0,1,n)])

def safe_slots(point, quads, radius):
    if radius < 0 or not np.isfinite(radius): raise ValueError("bad radius")
    hits=[i for i,q in enumerate(quads) if polygon_margin(q,np.asarray(point))>radius]
    return hits[0] if len(hits)==1 else None

def run():
    m=read_pin(HERE/'private/manual-v1.json',MANUAL_SHA)
    frames=read_pin(SRC/'PRIVATE-editorial-dec31-blind-manual-v1.json',BODIES_SHA)['frames']
    sources=read_pin(SRC/'PRIVATE-editorial-dec31-manifest.json',MANIFEST_SHA)['new_sources']
    assert len(m['grid_reference'])==len(frames)==len(sources)==4
    frozen=BOARD/'visible-grid/detect_visible_grid.py'
    assert hashlib.sha256(frozen.read_bytes()).hexdigest()=='2a91251afab3a6dd64f0b8d789cb3f573c56d8c98ff06bf83d112a3c4a126bf6'
    states=collections.Counter()
    for src in sources:
        h,im=read_image(SRC/'private'/src['file'])
        assert h==src['content_sha256'] and im.size==(1024,576)
        output=detect(im,h,[0,0,*im.size])
        states[str(output['status'])+':'+str(output['reason'])]+=1
    q=np.array([[[a,404],[b,404],[d,438],[c,438]] for a,b,c,d in m['bench_quad_xyxy_at_404_438']],float)
    p=interpolate_edges(q[0],q[-1])
    held=m['split']['check_bench_cols']
    c=np.linalg.norm(p[held].mean(axis=1)-q[held].mean(axis=1),axis=1)
    e=np.linalg.norm(p[held]-q[held],axis=2)
    ref=next(f for f in frames if f['sha256']==m['source_sha256'])
    boxes=sorted([r['roi_xyxy'] for r in ref['coarse_visible_body_refs'] if r['region']=='bench' and r['status']=='visible'])
    assert len(boxes)==len(m['foot_support_xy'])==7
    mids=np.array([[(a+c)/2,(b+d)/2] for a,b,c,d in boxes])
    counts={}
    for name,points in [('manual_support',m['foot_support_xy']),('body_box_center_proxy',mids)]:
      for scope,geom in [('manual_quads',q),('two_endpoint_interpolation',p)]:
       for radius in m['split']['source_pixel_contact_radius_sensitivity']:
        idx=[safe_slots(pt,geom,radius) for pt in points]
        counts[f'{name}:{scope}:r{radius}']={'correct_screen_pad':sum(i==j for j,i in enumerate(idx)),'withheld':idx.count(None),'other_pad':sum(i is not None and i!=j for j,i in enumerate(idx))}
    return dict(scope='development only: four correlated 1024x576 prelaunch stills; one bench overlay; partial non-exhaustive manual support',board_reference_eligible=0,board_gate_results=states,board_accuracy=None,manual_fit_endpads=2,heldout_interior_pads=7,mean_abs_center_err_px=round(float(c.mean()),3),max_center_err_px=round(float(c.max()),3),max_corner_err_px=round(float(e.max()),3),manual_contacts=7,radius_curves=counts,manual_grid_oracle=None,qualification=False,switch_default=False)

if __name__=='__main__':
    print(json.dumps(run(),indent=2,sort_keys=True))
