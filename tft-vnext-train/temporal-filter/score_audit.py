"""Fixed-threshold risk/coverage audit for the frozen synthetic classifiers.
Curves are descriptive holdout results and never used to select deployed policy."""
import argparse,json
from pathlib import Path
import numpy as np
from simulate import dataset,FIELDS
from temporal import FeatureStream,probability

THRESHOLDS=(0.,.5,.6,.7,.8,.9,.95,.97,.98,.99,.995,.998)
def audit(card,split):
    model=card["models"];rows={m:[] for m in model};candidates={m:[] for m in model}
    for e in dataset(split):
        streams={k:FeatureStream(k) for k in ("independent","causal")}
        for frame,g in zip(e["frames"],e["gold"]):
            features={k:s.transform(frame)[0] for k,s in streams.items()}
            for name,m in model.items():
                for f in FIELDS:
                    if not g[f]["eligible"]:continue
                    candidates[name].extend((probability(m,r["x"]),int(r["candidate"]==g[f]["value"])) for r in features[m["mode"]][f])
                    # if exact probability tie, outcome tie-break must not depend on
                    # gold; simulator rarely ties, but use feature rank explicitly
                    ranked2=sorted(enumerate(features[m["mode"]][f]),key=lambda x:(-probability(m,x[1]["x"]),x[0]))
                    if ranked2:
                        r=ranked2[0][1];p=probability(m,r["x"]);marg=p-probability(m,ranked2[1][1]["x"]) if len(ranked2)>1 else p
                        rows[name].append((p,marg,int(r["candidate"]==g[f]["value"])))
                    else:rows[name].append((-1.,0.,0))
    out={}
    for n,r in rows.items():
        a=np.array(r);p=a[:,0];m=a[:,1];y=a[:,2];curve=[]
        for t in THRESHOLDS:
            idx=(p>=t)&(m>=0.)
            cnt=int(idx.sum());correct=int(y[idx].sum())
            curve.append({"threshold":t,"accepted":cnt,"correct":correct,"precision":correct/cnt if cnt else None,"coverage":cnt/len(a)})
        b=np.array(candidates[n]); calib=[]
        for i in range(10):
            ix=(b[:,0]>=i/10)&(b[:,0]<(i+1)/10 if i!=9 else b[:,0]<=1)
            if ix.sum():calib.append({"lo":i/10,"hi":(i+1)/10,"n":int(ix.sum()),"mean_score":float(b[ix,0].mean()),"fraction_correct":float(b[ix,1].mean())})
        out[n]={"eligible":len(a),"risk_coverage_curve":curve,
                "candidate_brier_descriptive":float(((b[:,0]-b[:,1])**2).mean()),
                "candidate_ece_descriptive":sum(c["n"]*abs(c["mean_score"]-c["fraction_correct"]) for c in calib)/len(b),"reliability_bins":calib}
    return out
def main():
    ap=argparse.ArgumentParser();ap.add_argument("--model",type=Path,required=True);ap.add_argument("--out",type=Path,required=True);a=ap.parse_args()
    card=json.loads(a.model.read_text());out={"status":"descriptive_generated_only_never_policy_selection"}
    for split in ("fresh_test","fresh_ood","fresh_stress"):out[split]=audit(card,split)
    a.out.write_text(json.dumps(out,indent=2)+"\n")
if __name__=="__main__":main()
