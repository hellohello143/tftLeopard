"""Public aggregate-only replayer, grouping by source creator before bootstrapping."""
import os
for k in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS']:os.environ[k]='1'
import argparse,hashlib,json,sys,time
from pathlib import Path
import numpy as np
from PIL import Image
P=Path(__file__).resolve().parent;E=P.parent;F=E/'fast-region-proposals';V=E/'native-marker-v2'
for d in (F,V,E/'thumbnail-ridges-fast'):sys.path.insert(0,str(d))
from backend import load_v2
from fast_ridges import locate
from evaluate import pairs,load
def ratio(n,d):return n/d if d else None
def interval(v):
    return [round(float(x),3) for x in np.percentile(v,[2.5,97.5])]
def bootstrap(groups,*,seed=20261230,rep=20000):
    # rows aggregate [refs, prior hits, ridge8 hits]. Resample creators,
    # not individual bodies or frames, so prolific creators remain clustered.
    a=np.asarray(groups,float);rng=np.random.default_rng(seed)
    draws=a[rng.integers(0,len(groups),(rep,len(groups)))].sum(axis=1)
    delta=(draws[:,2]-draws[:,1])/draws[:,0];return interval(delta)
def run():
    files=[E/k/'private/frozen-reference.json' for k in ['ridge-body-refine','ridge-transfer','ridge-verifier','thumbnail-ridges','lowres-board-scale','sparse-rail-cascade']]
    seen=set();rows=[];coverage=0;mod=load_v2(F/'private/region_stats.so',V/'private/marker_parts.so');m,c=load(E/'v2/weights.npz');arms=['prior','ridge8','ridge16']
    for manifest in files:
        for row in json.loads(manifest.read_text())['rows']:
            file=E.parents[1]/row['file'];dig=hashlib.sha256(file.read_bytes()).hexdigest();assert dig==row['sha256'] and dig not in seen;seen.add(dig)
            if not row.get('board',True):coverage+=1;continue
            name=file.name.split('-20')[0];refs=[v['xyxy'] for v in row['refs']]
            with Image.open(file) as im:
                rgb=im.convert('RGB');assert rgb.size==(640,360)
                assert all(hashlib.sha256(rgb.crop(v['xyxy']).tobytes()).hexdigest()==v['crop_sha256'] for v in row['refs'])
                p=[v['estimated_body_xyxy'] for v in mod.detect_hybrid(np.asarray(rgb),m,c)]
                r=[v['body_xyxy'] for v in locate(rgb,16)]
            seen_arms={k:dict(hits=pairs(b,refs),proposals=len(b)) for k,b in zip(arms,[p,r[:8],r])};rows.append((name,len(refs),seen_arms))
    total=sum(n for _,n,_ in rows);creators=sorted(set(q[0] for q in rows));summ={}
    for arm in arms:
        n=sum(q[2][arm]['hits'] for q in rows);u=sum(q[2][arm]['proposals'] for q in rows)
        by=[sum(q[2][arm]['hits'] for q in rows if q[0]==g)/sum(q[1] for q in rows if q[0]==g) for g in creators]
        summ[arm]=dict(body_matches=n,selected_bodies=total,matched_fraction=round(n/total,4),missed=total-n,proposals=u,unmatched_to_selected=u-n,macro_creator_mean=round(float(np.mean(by)),4),macro_creator_minmax=[round(float(min(by)),4),round(float(max(by)),4)])
    grouped=[[sum(n for g,n,x in rows if g==c),sum(x['prior']['hits'] for g,n,x in rows if g==c),sum(x['ridge8']['hits'] for g,n,x in rows if g==c)] for c in creators]
    delta=[r-p for n,p,r in grouped];frame_delta=[x['ridge8']['hits']-x['prior']['hits'] for _,_,x in rows]
    return dict(scope='Retrospective union of all non-overlapping prior low-resolution Twitch body cohorts, including earlier development and diagnostic data; not an unexposed locked benchmark. SHA-verified source bytes+all partial reference crops; one externally identified carousel excluded. One-to-one body IoU>=.50, never champion ID/complete-board accuracy. Cluster bootstrap intervals describe variability within ten convenience-sampled creators, not uncertainty on the global playerbase. No per-source data, labels or media provided.',unique_sources=len(seen),board_videos=len(rows),omitted_carousels=coverage,creators_with_boards=len(creators),actual_reviewed_bodies=total,arms=summ,paired_comparison=dict(ridge8_minus_prior_rate=round((summ['ridge8']['body_matches']-summ['prior']['body_matches'])/total,4),interval95_within_observed_creators=bootstrap(grouped),resampled_creator_clusters=20000,creator_groups_improved_tied_worse=[sum(i>0 for i in delta),sum(i==0 for i in delta),sum(i<0 for i in delta)],frames_improved_tied_worse=[sum(i>0 for i in frame_delta),sum(i==0 for i in frame_delta),sum(i<0 for i in frame_delta)]))
if __name__=='__main__':print(json.dumps(run(),indent=2))
