"""Full exhaustive source review metrics, no claim of unit identity."""
import numpy as np
from scipy.optimize import linear_sum_assignment
def iou(a,b):
 n=max(0,min(a[2],b[2])-max(a[0],b[0]))*max(0,min(a[3],b[3])-max(a[1],b[1]));return n/max(1e-12,(a[2]-a[0])*(a[3]-a[1])+(b[2]-b[0])*(b[3]-b[1])-n)
def matches(a,b,cut=.5):
 if not a or not b:return []
 q=np.array([[iou(x,y) for y in b] for x in a]);i,j=linear_sum_assignment((q>=cut)*(max(q.shape)+1+q),maximize=True);return [(int(x),int(y)) for x,y in zip(i,j) if q[x,y]>=cut]
def at_threshold(rows,threshold,cut=.5):
 tp=fp=fn=0;negative=negative_fp=0;by={};overlap=[];sub={k:[0,0] for k in ['bench','neutral','partial_visible']}
 for r in rows:
    p=[v for v in r['predictions'] if v['score']>=threshold];gt=r['targets'];b=[v['bbox'] for v in p];g=[v['bbox'] for v in gt];m=matches(b,g,cut);hit={j for i,j in m}
    counts=[len(m),len(p)-len(m),len(g)-len(m)];tp+=counts[0];fp+=counts[1];fn+=counts[2]
    a=by.setdefault(r['scene'],[0,0,0]);a[:]=[x+y for x,y in zip(a,counts)]
    if not gt:negative+=1;negative_fp+=bool(p)
    overlap.extend(iou(b[i],g[j]) for i,j in m)
    for j,z in enumerate(gt):
       for k,flag in [('bench',z['zone']=='bench'),('neutral',z['kind']=='visible_neutral_actor'),('partial_visible',z['visibility']=='partial_visible')]:
          if flag:sub[k][0]+=1;sub[k][1]+=j in hit
 def ratio(a,b):return a/b if b else None
 def measures(t,f,n):return dict(tp=t,fp=f,fn=n,precision=ratio(t,t+f),recall=ratio(t,t+n),f1=ratio(2*t,2*t+f+n))
 return dict(**measures(tp,fp,fn),mean_matched_iou=float(np.mean(overlap)) if overlap else None,negative_frames=negative,negative_frames_with_false_regions=negative_fp,subgroup_recall={k:dict(refs=a[0],hits=a[1],recall=ratio(a[1],a[0])) for k,a in sub.items()},scenes={k:measures(*a) for k,a in by.items()})
def ap(rows,cut):
 # Score-ranked greedy matching; 101-point interpolated AP, separate from threshold cardinality.
 n=sum(len(r['targets']) for r in rows)
 if n==0:return None
 pred=[(v['score'],i,j,v['bbox']) for i,r in enumerate(rows) for j,v in enumerate(r['predictions'])]
 pred.sort(key=lambda x:(-x[0],x[1],x[2]));used=set();hits=[]
 for _,i,_,b in pred:
    gt=rows[i]['targets'];avail=[(iou(b,v['bbox']),j) for j,v in enumerate(gt) if (i,j) not in used]
    best=max(avail,default=(0,-1))
    hits.append(best[0]>=cut)
    if hits[-1]:used.add((i,best[1]))
 if not hits:return 0.
 t=np.cumsum(hits);rec=t/n;prec=t/np.arange(1,len(t)+1)
 return float(np.mean([max([0.]+prec[rec>=r].tolist()) for r in np.linspace(0,1,101)]))
def choose(rows,thresholds=(.05,.1,.2,.3,.4,.5,.6,.7,.8,.9,.95)):
 if not any(r['targets'] for r in rows):raise ValueError('calibration needs visible body positives')
 tries=[(t,at_threshold(rows,t)) for t in thresholds]
 best=max(tries,key=lambda x:(x[1]['f1'] or 0,x[1]['precision'] or 0,x[0]))
 return best[0],best[1]
