"""Retrospective old 30-board cohort and generated markerless silhouette controls."""
import sys,time,json,hashlib
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFilter
from scipy.optimize import linear_sum_assignment
from combine import run,candidates
from silhouette import iou
P=Path(__file__).resolve().parent;E=P.parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def match(a,b):
 if not a or not b:return []
 q=np.array([[iou(x,y) for y in b]for x in a]);i,j=linear_sum_assignment((q>=.5)*(max(q.shape)+1+q),maximize=True)
 return [(int(x),int(y)) for x,y in zip(i,j) if q[x,y]>=.5]
def verify():
 f=json.loads((P/'private/freeze.json').read_text());assert all(sha(P/k)==v for k,v in f['code_sha256'].items())
ARMS=['ridge8','ridge16','ridge24','silhouette8','silhouette16','silhouette24','mixed16','mixed24']
def aggregate():return {k:dict(refs=0,proposals=0,matches=0,weak_refs=0,weak_matches=0,marker_absent_refs=0,marker_absent_matches=0,ms=[]) for k in ARMS}
def add(agg,raw,refs,idx,repeats=2):
    first={};gt=[x['xyxy'] for x in refs];w=[x['xyxy'] for x in refs if x.get('rail_class')=='dark_or_weak'];no=[x['xyxy'] for x in refs if x.get('rail_class')=='not_observed']
    for rep in range(repeats+1):
     for k in ARMS[::1 if (idx+rep)%2 else -1]:
        t=time.perf_counter();r=run(raw,k,'board_verified');enc=json.dumps(r,allow_nan=False);dt=(time.perf_counter()-t)*1000;a=agg[k]
        if rep:assert first[k]==enc;a['ms'].append(dt);continue
        first[k]=enc;pb=[v['bbox_xyxy_px'] for v in r['candidates']];a['refs']+=len(gt);a['proposals']+=len(pb);a['matches']+=len(match(pb,gt));a['weak_refs']+=len(w);a['weak_matches']+=len(match(pb,w));a['marker_absent_refs']+=len(no);a['marker_absent_matches']+=len(match(pb,no))
def summarize(g):
 for a in g.values():
    ts=a.pop('ms');a.update(missed=a['refs']-a['matches'],unmatched=a['proposals']-a['matches'],p50_ms=round(float(np.median(ts)),1),p95_ms=round(float(np.percentile(ts,95)),1),warm_calls=len(ts))
 return g
def fixture(seed,number=5):
 """Original abstract shapes with no game likenesses and no rail/stroke/text marker."""
 rng=np.random.default_rng(seed);base=np.zeros((360,640,3),dtype=np.uint8)
 yy,xx=np.mgrid[:360,:640];noise=rng.normal(0,2,(360,640))
 for k,c in enumerate([70,93,109]):base[:,:,k]=np.clip(c+0.06*yy+noise+5*np.sin(xx/20),0,255).astype(np.uint8)
 im=Image.fromarray(base);d=ImageDraw.Draw(im)
 for x in range(108,532,44):
   for y in range(35,270,44):
     d.polygon([(x,y-14),(x+20,y-7),(x+20,y+7),(x,y+14),(x-20,y+7),(x-20,y-7)],outline=(91,113,129),width=1)
 places=[(163,60),(260,95),(375,136),(224,192),(410,234)]
 rr=[]
 for i,(x,y) in enumerate(places[:number]):
    x+=int(rng.integers(-8,9));y+=int(rng.integers(-4,5));w=int(rng.integers(17,25));h=int(rng.integers(25,33));l=x-w//2;t=y-h//2;r=l+w;b=t+h
    colors=[(180,80,50),(90,169,151),(170,112,179),(201,176,92),(80,180,240)];c=colors[i];dark=(24,35,42);hi=tuple(min(254,v+35) for v in c)
    d.polygon([(l+2,b-2),(l+5,t+10),(l+3,t+8),(x,t),(r-4,t+7),(r-3,t+12),(r-1,b-3),(x+2,b-6),(x,b),(x-4,b-5)],fill=c,outline=dark,width=2)
    d.ellipse((x-4,t+4,x+4,t+12),fill=hi,outline=dark)
    d.line((l+5,t+16,r-5,t+21),fill=dark,width=2);d.line((x,t+12,x-2,b-7),fill=hi,width=2)
    rr.append(dict(xyxy=[l,t,r,b],rail_class='not_observed'))
 return im,rr
def go():
 verify();g=aggregate();seen=set();count=0
 for key in ['ridge-body-refine','ridge-transfer','ridge-verifier','thumbnail-ridges','lowres-board-scale','sparse-rail-cascade']:
  for row in json.loads((E/key/'private/frozen-reference.json').read_text())['rows']:
    p=E.parents[1]/row['file'];assert sha(p)==row['sha256'] and row['sha256'] not in seen;seen.add(row['sha256'])
    if not row.get('board',True):continue
    with Image.open(p) as im:
        rgb=im.convert('RGB');assert rgb.size==(640,360);assert all(hashlib.sha256(rgb.crop(v['xyxy']).tobytes()).hexdigest()==v['crop_sha256'] for v in row['refs'])
    add(g,p.read_bytes(),row['refs'],count);count+=1
 # 16 previously classified non-game/result examples; reduce derived raster only, no new source.
 negs=[r for r in json.loads((E/'carousel-phase-evidence/private/frozen-phase.json').read_text())['rows'] if r['screen']=='rejected_non_game_or_ending']
 neg={k:dict(forced_candidates=0,frames_with_candidate=0,correct_unknown_gate=0) for k in ['ridge24','silhouette24','mixed24']}
 for r in negs:
    p=E.parent/'modern-global-acquisition/private'/r['file'];assert sha(p)==r['sha256']
    with Image.open(p) as im:
        rgb=im.convert('RGB').resize((640,360),Image.Resampling.BILINEAR)
        for k,a in neg.items():
           v=candidates(rgb,k,'board_verified');a['forced_candidates']+=len(v);a['frames_with_candidate']+=bool(v);a['correct_unknown_gate']+=not candidates(rgb,k,'unknown')
 import io
 syn=aggregate();empty={k:0 for k in ['ridge24','silhouette24','mixed24']}
 for i in range(6):
    im,rr=fixture(900+i);b=io.BytesIO();im.save(b,format='PNG');add(syn,b.getvalue(),rr,i,1)
    im,_=fixture(1200+i,0)
    for k in empty:empty[k]+=len(candidates(im,k,'board_verified'))
 return dict(scope='Retrospective 30 old actual 640 boards previously reviewed across ten observed creators. Two old cohorts (150 refs) inspected in initial design, no screenshot model fitting; other old sources still not fresh benchmark. Generated abstract markerless fixtures and derived 640 old known non-game/result controls separate. Same budget comparisons preserve duplicates, no false-positive estimate from partial labels. Unknown caller scene emits nothing. Geometry only; no identities or game state.',old_boards=count,old_actual=summarize(g),prior_wrong_scene_derived_controls=dict(frames=len(negs),arms=neg),generated_markerless_only=dict(frames=6,shapes_per_frame=5,arms=summarize(syn),empty_original_pattern_controls=dict(frames=6,forced_candidates=empty)))
if __name__=='__main__':print(json.dumps(go(),indent=2))
