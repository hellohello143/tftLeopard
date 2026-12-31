"""Fixed existing 148 prior stage cases; no new footage."""
import collections,json,time,sys,os
from pathlib import Path
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
from PIL import ImageDraw
import numpy as np
P=Path(__file__).resolve().parent;sys.path.insert(0,str(P.parent))
from eval_lowres_stage_track_dev import datasets,truth,status,down,translated,erased,text,no_stage_rail
import raw_padded as new
old=new.old;F=new.F
def st(v):return {'n':len(v),'p50':round(float(np.median(v)),3),'p95_nearest_rank':round(float(sorted(v)[int(np.ceil(.95*len(v)))-1]),3)}
def sig(z):return {k:v for k,v in z.items() if k!='elapsed_ms'}
def main():
    old.configure();refs=truth();cases=[]
    for g,rows in datasets().items():
        for i,(im,r) in enumerate(rows):
            gt=refs[g,i][F]
            for jpeg in (False,True):cases.append((g+'/'+('jpeg73' if jpeg else 'plain'),down(im,jpeg),gt))
            if gt[0]!='agreed_readable':continue
            for n,dx,dy in [('left_shift',-75,8),('right_shift',85,5),('lower_shift',38,20)]:
                cases.append(('generated_'+n,down(translated(im,dx,dy),True),gt))
            b=r['rater1_tight_roi_xyxy'];a=erased(im,b)
            cases.append(('generated_hidden',down(a,True),('agreed_hidden',None)))
            cases.append(('generated_hidden',down(translated(a,85,5),True),('agreed_hidden',None)))
            c=text(a,(685,18));cases.append(('generated_hidden',down(c,True),('agreed_hidden',None)))
            d=no_stage_rail(im);dr=ImageDraw.Draw(d);dr.rectangle((620,43,915,48),fill=(6,11,15));dr.rectangle((742,44,914,47),fill=(66,172,186));d=text(d,(637,19));cases.append(('generated_hidden',down(d,True),('agreed_hidden',None)))
    assert len(cases)==148
    counts=collections.defaultdict(collections.Counter);timing=collections.defaultdict(list);frozen=[]
    for g,im,gt in cases:
        a=old.predict(im);b,au=new.predict(im);frozen.append((sig(a),sig(b),au))
        q=counts[g];q['cases']+=1;q.update({k:int(v) for k,v in au.items()})
        q['old_'+status(a['fields'][F]['value'],gt)]+=1;q['new_'+status(b['fields'][F]['value'],gt)]+=1
        for f in old.base.FIELDS[1:]:assert a['fields'][f]==b['fields'][f];q['other_fields_exact']+=1
        if a['fields'][F]['value'] is not None:assert sig(a)==sig(b);q['existing_admission_exact']+=1
        if sig(a)==sig(b):q['full_records_exact']+=1
        if au['corroborated'] and not au['admitted']:q['conservative_conflict_withheld']+=1
    for n in range(2):
        for i,(g,im,gt) in enumerate(cases):
            for arm in ('old','new') if (n+i)%2 else ('new','old'):
                t=time.perf_counter_ns()
                if arm=='old':z=old.predict(im)
                else:z,a=new.predict(im);assert a==frozen[i][2]
                dt=(time.perf_counter_ns()-t)/1e6;assert sig(z)==frozen[i][0 if arm=='old' else 1]
                timing[g,arm].append(dt);timing['all',arm].append(dt)
    print(json.dumps({'scope':'Existing 148 historical development/staged correlated ordinary/translated/hidden controls, optional raw guard view only. No new source corpus or qualifications, default unchanged. Two warm alternating decoded full-frame calls per case/arm.','counts':dict(counts),'full_frame_ms':{'/'.join(k):st(v) for k,v in timing.items()}},indent=2))
if __name__=='__main__':main()
