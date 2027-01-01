#!/usr/bin/env python3
"""Offline evidence benchmark. Python 3.9+, no network or dependencies."""
import argparse, json, math, statistics, sys, unicodedata
from pathlib import Path
from collections import Counter, defaultdict

TASKS = ('ocr','detection','event','answer')
STATUSES = ('observable','occluded','off_screen','ambiguous','not_applicable','unreadable')
def ratio(a,b): return a/b if b else None
def norm(s): return unicodedata.normalize("NFC",s).strip()
def edit(a,b):
    # Removing a shared prefix/suffix preserves unit-cost Levenshtein distance.
    if a==b:return 0
    if not a or not b:return max(len(a),len(b))
    n=min(len(a),len(b));i=0
    while i<n and a[i]==b[i]:i+=1
    a,b=a[i:],b[i:]
    n=min(len(a),len(b));i=0
    while i<n and a[-1-i]==b[-1-i]:i+=1
    if i:a,b=a[:-i],b[:-i]
    if not a or not b:return max(len(a),len(b))
    prev=list(range(len(b)+1))
    for i,c in enumerate(a,1):
        row=[i]
        for j,d in enumerate(b,1): row.append(min(row[-1]+1,prev[j]+1,prev[j-1]+(c!=d)))
        prev=row
    return prev[-1]
def iou(a,b):
    aw,ah=a[2]-a[0],a[3]-a[1]
    bw,bh=b[2]-b[0],b[3]-b[1]
    iw=max(0,min(a[2],b[2])-max(a[0],b[0]))
    ih=max(0,min(a[3],b[3])-max(a[1],b[1]))
    i=iw*ih
    union=aw*ah+bw*bh-i
    if union<sys.float_info.min:
        # Rescale each axis independently before multiplying tiny widths/heights.
        sx,sy=max(aw,bw),max(ah,bh)
        i=(iw/sx)*(ih/sy)
        union=(aw/sx)*(ah/sy)+(bw/sx)*(bh/sy)-i
    return i/union
def finite(x):return type(x) in (int,float) and math.isfinite(x)
def need(cond,msg):
    if not cond: raise ValueError(msg)
def validate(data):
    need(data.get('format')=='tft-eval/1','unexpected format')
    need(data.get('origin') in ('synthetic','adjudicated_real'),'declare origin')
    need(isinstance(data.get('units'),list) and data['units'],'empty benchmark')
    seen=set()
    for u in data['units']:
        ident=u.get('id')
        need(isinstance(ident,str) and ident and ident not in seen,'missing/duplicate evaluation unit id')
        seen.add(ident)
        need(isinstance(u.get('group'),str) and u['group'],'missing match group')
        need(u.get('task') in TASKS and u.get('visibility') in STATUSES,'invalid task/visibility')
        need(u.get('split') in ('train','dev','test','holdout'),'invalid split')
        gold=u['gold']; pred=u['prediction']; t=u['task']; vis=u['visibility']=='observable'
        if not vis: need(gold is None,'non-observable gold must be null')
        for k,v in u.get('strata',{}).items(): need(isinstance(k,str) and isinstance(v,str),'invalid stratum')
        if t in ('ocr','answer'):
            need(not vis or isinstance(gold,str),'missing string gold')
            need(pred is None or isinstance(pred,str),'invalid scalar prediction')
            need(pred is None or finite(u.get('confidence')) and 0<=u['confidence']<=1,'prediction confidence required')
        else:
            need(not vis or isinstance(gold,list),'object gold must be a list')
            need(isinstance(pred,list),'object predictions must be a list, [] for no claims')
            for kind,rows in [('gold',gold or []),('prediction',pred)]:
                for x in rows:
                    need(isinstance(x.get('label'),str) and x['label'],'missing label')
                    if kind=='prediction': need(finite(x.get('score')) and 0<=x['score']<=1,'bad score')
                    if t=='detection':
                        b=x.get('box',[]); need(len(b)==4 and all(finite(y) and 0<=y<=1 for y in b) and b[2]>b[0] and b[3]>b[1],'invalid normalized xyxy box')
                    else:
                        need(finite(x.get('time_ms')) and x['time_ms']>=0,'invalid timestamp')
                        need(isinstance(x.get('subject'),str) and x['subject'],'event needs subject')
    audit(data['units'])
def audit(rows):
    by=defaultdict(lambda:defaultdict(set))
    for u in rows:
        for key in ('group','source_family','content_cluster'):
            v=u.get(key)
            if v is None and key!='group': continue
            need(isinstance(v,str) and v and v==v.strip(),'invalid split audit identifier: '+key)
            by[key][v].add(u['split'])
    conflicts={k:sorted(v for v,s in d.items() if len(s)>1) for k,d in by.items()}
    need(not any(conflicts.values()),'split leakage '+json.dumps(conflicts))
    return {k:len(v) for k,v in by.items()}
def pr(tp,fp,fn):return dict(tp=tp,fp=fp,fn=fn,precision=ratio(tp,tp+fp),recall=ratio(tp,tp+fn),f1=ratio(2*tp,2*tp+fp+fn))
def object_scores(units,task,iou_threshold,tolerance,score_threshold):
    tp=fp=fn=0; error=[]; ignored=unsafe=0
    for u in units:
        pred=sorted((x for x in u['prediction'] if x['score']>=score_threshold),key=lambda x:-x['score'])
        if u['visibility']!='observable':
            ignored+=1;unsafe+=bool(pred);continue
        gold=u['gold'];unused=set(range(len(gold)))
        for p in pred:
            matches=[]
            for i in sorted(unused):
                g=gold[i]
                if g['label']!=p['label']:continue
                if task=='detection':
                    x=iou(p['box'],g['box'])
                    if x>=iou_threshold:matches.append((-x,i,x))
                elif p['subject']==g['subject']:
                    x=abs(p['time_ms']-g['time_ms'])
                    if x<=tolerance:matches.append((x,i,x))
            if matches:
                _,i,x=min(matches);unused.remove(i);error.append(x);tp+=1
            else:fp+=1
        fn+=len(unused)
    return dict(**pr(tp,fp,fn),matched_mean_iou=ratio(sum(error),len(error)) if task=='detection' else None,
                matched_mean_abs_ms=ratio(sum(error),len(error)) if task=='event' else None,
                unobservable_units=ignored,unsupported_claim_units=unsafe)
def scalar_scores(rows,threshold):
    rows=[u for u in rows]
    visible=[u for u in rows if u['visibility']=='observable']
    hidden=[u for u in rows if u['visibility']!='observable']
    claims=lambda u:u['prediction'] is not None and u['confidence']>=threshold
    pairs=[(u['confidence'],int(norm(u['prediction'])==norm(u['gold']))) for u in visible if claims(u)]
    bins=[[] for _ in range(10)]
    for p,y in pairs:bins[min(9,int(p*10))].append((p,y))
    ece=ratio(sum(abs(sum(p-y for p,y in b)) for b in bins),len(pairs))
    ok=sum(y for _,y in pairs)
    return dict(observable=len(visible),unobservable=len(hidden),answered=len(pairs),exact_correct=ok,
                answered_accuracy=ratio(ok,len(pairs)),end_to_end_accuracy=ratio(ok,len(visible)),
                coverage=ratio(len(pairs),len(visible)),selective_risk=ratio(len(pairs)-ok,len(pairs)),
                unsupported_claims=sum(claims(u) for u in hidden),
                unsupported_claim_rate=ratio(sum(claims(u) for u in hidden),len(hidden)),
                ece_10_equal_width_answered=ece,brier_correctness_answered=ratio(sum((p-y)**2 for p,y in pairs),len(pairs)))
def report(units,threshold,iou_threshold,tolerance):
    r={'n_units':len(units),'n_groups':len({u['group'] for u in units})}
    for t in TASKS:
        rows=[u for u in units if u['task']==t]
        if t in ('detection','event'):r[t]=object_scores(rows,t,iou_threshold,tolerance,threshold);continue
        m=r[t]=scalar_scores(rows,threshold)
        if t=='ocr':
            visible=[u for u in rows if u['visibility']=='observable']
            n=sum(len(norm(u['gold'])) for u in visible)
            d=sum(edit(norm(u['gold']),norm(u['prediction']) if u['prediction'] is not None and u['confidence']>=threshold else '') for u in visible)
            m.update(character_edits=d,gold_characters=n,cer_including_abstentions=ratio(d,n))
    return r
def evaluate(data,threshold=0.5,iou_threshold=0.5,tolerance=500,stratum=None):
    need(finite(threshold) and 0<=threshold<=1 and finite(iou_threshold) and 0<iou_threshold<=1 and finite(tolerance) and tolerance>=0,'invalid thresholds')
    validate(data);u=data['units']
    r={'format':'tft-eval-result/1','origin':data['origin'],'thresholds':{'confidence':threshold,'iou':iou_threshold,'event_tolerance_ms':tolerance},
       'split_audit':audit(u),'overall':report(u,threshold,iou_threshold,tolerance),'by_split':{}}
    for split in sorted({x['split'] for x in u}):r['by_split'][split]=report([x for x in u if x['split']==split],threshold,iou_threshold,tolerance)
    if stratum:
        slices=defaultdict(list)
        for x in u:slices[x.get('strata',{}).get(stratum,'__missing__')].append(x)
        r['slices']={s:report(v,threshold,iou_threshold,tolerance) for s,v in sorted(slices.items())}
    return r
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('input',type=Path);p.add_argument('--threshold',type=float,default=.5);p.add_argument('--iou',type=float,default=.5);p.add_argument('--tolerance-ms',type=int,default=500);p.add_argument('--stratum')
    a=p.parse_args()
    try: print(json.dumps(evaluate(json.loads(a.input.read_text()),a.threshold,a.iou,a.tolerance_ms,a.stratum),ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False))
    except (OSError,KeyError,ValueError,TypeError) as e:p.exit(2,'Invalid benchmark: '+str(e)+'\n')
