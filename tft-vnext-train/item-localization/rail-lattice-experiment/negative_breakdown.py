"""Break frozen negative controls down without selecting or tuning any parameter."""
import json
from pathlib import Path
import time
import numpy as np
from evaluate_lattice import groups,match,stats,discover,fixed_grid,discover_lattice
CFG=(.15,.08,.045)
KINDS=("flat","clutter_only","single_visible","incomplete_two_visible")
def main():
    funcs={"fixed_grid":lambda im,roi,s:fixed_grid(roi,s),
           "edge":discover,"lattice":lambda im,roi,s:discover_lattice(im,roi,s,cfg=CFG)}
    total={k:{m:np.zeros(3,dtype=int) for m in funcs} for k in KINDS}
    lat={k:{m:[] for m in funcs} for k in KINDS}
    none={k:{m:0 for m in funcs} for k in KINDS}
    for j,(im,roi,s,gt) in enumerate(groups("negative")):
        k=KINDS[j//10]
        for m,f in funcs.items():
            t=time.perf_counter();pred=f(im,roi,s);lat[k][m].append((time.perf_counter()-t)*1000)
            total[k][m]+=match([p["hint_xyxy"] for p in pred],gt);none[k][m]+=not bool(pred)
    report={k:{m:dict(stats(total[k][m],lat[k][m]),no_proposal_groups=none[k][m],groups=10) for m in funcs} for k in KINDS}
    print(json.dumps(report,indent=2))
if __name__=="__main__":main()

