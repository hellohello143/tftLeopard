"""Prior known source dimming and overlay simulations, not fresh actual planner data."""
import collections,json,time
from pathlib import Path
from PIL import Image,ImageEnhance,ImageDraw
from eval_stage_crosscheck import datasets,sha,stat,D,S
from eval_lowres_dev import down,truth,status
import lowres_dim_exposure_v2 as new
from lowres_dim_exposure_candidate import base,F

def dim(im,f):return ImageEnhance.Brightness(im).enhance(f)
def tinted(im,f):return Image.blend(im,Image.new('RGB',im.size,(22,18,36)),f)

def main():
    new.configure();refs=truth();scores=collections.defaultdict(collections.Counter);times=collections.defaultdict(list);audit=collections.Counter();fns={'base':base.predict,'exposure':new.predict};known={}
    for k,rf in [('live_dev','highres-live-consensus-reference.json'),('staged','official-consensus-reference.json')]:
        for r in json.loads((D/rf).read_text())['rows']:known[k,r['source_sha256'],r['field']]=r
    def measure(k,n,im,gt):
        rr={}
        for key,fn in fns.items():
            t=time.perf_counter_ns();z=fn(im);times[k,n,key].append((time.perf_counter_ns()-t)/1e6);rr[key]=z
            for f,g in gt.items():g=status(z['fields'][f]['value'],g);scores[k,n,key][g]+=1;scores[k,n,key,f][g]+=1
        a,b=rr.values();audit[k,n,'exposure_invoked']+=int(b.get('dim_exposure_audit',{}).get('attempted',False));audit[k,n,'normalization_model_calls']+=b.get('dim_exposure_audit',{}).get('normalization_model_calls',0)
        for f in F:
            if a['fields'][f]['value'] is not None:
                if b['fields'][f]['value']==a['fields'][f]['value']:audit[k,n,'existing_value_preserved']+=1
                else:assert f==F[0] and b['fields'][f]['value'] is None and b['fields'][f]['reason']=='dim_source_edge_stage_geometry_uncertain';audit[k,n,'existing_stage_safety_veto']+=1
            elif b['fields'][f]['value'] is not None:audit[k,n,'new_candidate']+=1
    for k,rows in datasets().items():
        for i,(im,r) in enumerate(rows):
            lo=down(im,True)
            for n,x in [('normal_jpeg73',lo),('dim50',dim(lo,.50)),('dim35',dim(lo,.35)),('tinted55',tinted(lo,.55))]:measure(k,n,x,refs[k,i])
            if k!='live_dev':continue
            for f in F:
                q=known[k,r['source_sha256'],f]
                if q['status']!='agreed_readable':continue
                x,y,X,Y=q['rater1_tight_roi_xyxy'];a=im.copy();a.paste(im.crop((X+2,y,X+4,Y)).resize((X-x,Y-y)),(x,y));measure(k,'dim_erased_field',dim(down(a,True),.45),{f:('agreed_hidden',None)})
                if f==F[1]:area=(x-29,y-2,X+8,Y+3);a=im.copy();a.paste(im.crop((area[0],area[1]+19,area[2],area[3]+19)),area[:2]);measure(k,'dim_xp_substituted',dim(down(a,True),.45),{f:('agreed_hidden',None)})
                if f==F[2]:area=(x-25,y-3,X+12,Y+4);a=im.copy();a.paste(im.crop((area[0]+86,area[1],area[2]+86,area[3])),area[:2]);measure(k,'dim_streak_substituted',dim(down(a,True),.45),{f:('agreed_hidden',None)})
    print(json.dumps(dict(scope='Prior nine live-dev and sixteen staged known 1280 crops downsampled to 640/JPEG73, generated brightness/tinted dim layers and erased/XP/streak substitutions. Not actual planner sources and no previously scored prospective data accessed. Existing values never changed, dual transformed full token + original source physical/coin and PP corroboration. Full first-call timing only, no representative warm gate.',code_sha256=sha(Path(new.__file__)),counts={'/'.join(k):dict(v) for k,v in scores.items()},audit={'/'.join(k):v for k,v in audit.items()},full_call_ms={'/'.join(k):stat(v) for k,v in times.items()}),indent=2))
if __name__=='__main__':main()
