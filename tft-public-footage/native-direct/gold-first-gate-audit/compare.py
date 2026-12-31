"""Frozen historical development gold dedup comparison with pre-existing controls."""
from pathlib import Path
import collections,json,sys,os,time
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
P=Path(__file__).resolve().parent;sys.path.insert(0,str(P.parent))
import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageEnhance
from eval_lowres_gold_adaptive_dev import datasets,D,truth,down,status,synthetic
from eval_lowres_gold_adaptive_negatives import FONT
import same_coin as new
old=new.old;F=new.F
def sig(z):return {k:v for k,v in z.items() if k!='elapsed_ms'}
def st(v):return {'n':len(v),'p50':round(float(np.median(v)),3),'p95_nearest_rank':round(float(sorted(v)[int(np.ceil(.95*len(v)))-1]),3)}
def main():
    old.configure();refs=truth();cases=[];roi={}
    for g,f in [('live_dev','highres-live-consensus-reference.json'),('staged','official-consensus-reference.json')]:
        for q in json.loads((D/f).read_text())['rows']:
            if q['field']==F:roi[g,q['source_sha256']]=q.get('rater1_tight_roi_xyxy')
    for g,rows in datasets().items():
        for i,(im,r) in enumerate(rows):
            gt=refs[g,i][F]
            for k,z in [('plain',down(im)),('jpeg73',down(im,True)),('dim70',ImageEnhance.Brightness(down(im,True)).enhance(.7))]:cases.append((g+'/'+k,z,gt))
            if gt[0]!='agreed_readable':continue
            x,y,X,Y=box=roi[g,r['source_sha256']];h=Y-y
            if g=='live_dev':
                for val in [0,2,7,14,42,86,105,999,1036]:cases.append(('generated_positive',down(synthetic(im,box,val),True),('agreed_readable',val)))
                a=im.copy();a.paste(im.crop((X+2,y,X+5,Y)).resize((X-x,Y-y)),(x,y));cases.append(('generated_erased_neighbor',down(a,True),('agreed_hidden',None)))
                area=(x-25,y-3,X+12,Y+4);a=im.copy();a.paste(im.crop((area[0]+86,area[1],area[2]+86,area[3])),area[:2]);cases.append(('generated_erased_neighbor',down(a,True),('agreed_hidden',None)))
            blank=im.copy();b=ImageDraw.Draw(blank);b.rectangle((x-25,y-5,X+27,Y+5),fill=(22,29,30))
            for kind,word in [('neighbor_xp','XP 12'),('neighbor_streak','3/5'),('neighbor_text','LV 9'),('neutral_badge','99')]:
                z=blank.copy();d=ImageDraw.Draw(z);d.rounded_rectangle((x-19,y+1,x-10,y+h-1),radius=2,fill=(125,130,135));d.text((x,y-2),word,font=ImageFont.truetype(FONT,max(9,h)),fill=(216,221,217));cases.append(('generated_negative',down(z,True),('agreed_hidden',None)))
            z=blank.copy();d=ImageDraw.Draw(z);d.text((x-20,y-2),'XP',font=ImageFont.truetype(FONT,max(9,h)),fill=(202,165,87));d.text((x,y-2),'27',font=ImageFont.truetype(FONT,max(9,h)),fill=(214,230,220));cases.append(('generated_negative',down(z,True),('agreed_hidden',None)))
            z=blank.copy();d=ImageDraw.Draw(z);d.ellipse((x-16,y,x-9,Y),fill=(216,150,75));d.text((x,y-2),'12/36',font=ImageFont.truetype(FONT,max(9,h)),fill=(213,220,214));cases.append(('generated_negative',down(z,True),('agreed_hidden',None)))
    assert len(cases)==145
    s=collections.defaultdict(collections.Counter);times=collections.defaultdict(list);frozen=[]
    for k,im,gt in cases:
        a=old.predict(im);b,au=new.predict(im);frozen.append((sig(a),sig(b),au))
        c=s[k];c['cases']+=1;c.update({x:int(y) for x,y in au.items()})
        for name,z in [('old',a),('new',b)]:c[name+'_'+status(z['fields'][F]['value'],gt)]+=1
        for f in old.base.base.FIELDS[:2]:assert a['fields'][f]==b['fields'][f];c['other_field_exact']+=1
        if a['fields'][F]['value'] is not None or not au['lineage_verified']:
            assert sig(a)==sig(b);c['unchanged_full_record']+=1
        else:
            assert a['fields'][F]['value'] is None;c['proven_duplicate_lineage']+=1
    # two measured full-image calls per arm per case, alternating order; all
    # generated/old-diagnostic outputs checked exactly each pass.
    for n in range(2):
        for i,(k,im,gt) in enumerate(cases):
            for arm in ('old','new') if (n+i)%2 else ('new','old'):
                t=time.perf_counter_ns()
                if arm=='old':z=old.predict(im)
                else:z,au=new.predict(im);assert au==frozen[i][2]
                dt=(time.perf_counter_ns()-t)/1e6;assert sig(z)==frozen[i][0 if arm=='old' else 1]
                times[k,arm].append(dt);times['all',arm].append(dt)
    print(json.dumps({'scope':'Historical development/staged readbacks and previously generated controls only. Existing adaptive candidate compared with exact same nested component lineage candidate. 145 correlated cases; no qualification, no new source or training; two balanced warm decoded full-frame calls each.','counts':dict(s),'full_frame_ms':{'/'.join(k):st(v) for k,v in times.items()}},indent=2))
if __name__=='__main__':main()
