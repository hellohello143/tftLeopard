"""Old only: real past gold fields, codec/brightness, generated complete numbers and hidden controls."""
import collections,json,time,random
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageEnhance
from eval_stage_crosscheck import datasets,sha,stat,D
from eval_lowres_dev import truth,status,down
import lowres_gold_adaptive_candidate as new
from lowres_gold_adaptive_candidate import base,F

def synthetic(im,b,value):
    x,y,X,Y=b;w=X-x;h=Y-y;# preserve original gold coin and plate; replace only neighboring number area
    a=im.copy();s=4;W=max(w,10*len(str(value)))+6;patch=Image.new('RGB',(W*s,(h+4)*s),(27,32,35));font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',round(h*s*.93));d=ImageDraw.Draw(patch);bb=d.textbbox((0,0),str(value),font=font);txt=Image.new('RGB',(bb[2]-bb[0]+s,bb[3]-bb[1]+s),(27,32,35));ImageDraw.Draw(txt).text((-bb[0]+2,-bb[1]+2),str(value),font=font,fill=(215,221,213));n=txt.resize((max(4,min((W-3)*s,round(len(str(value))*h*.62*s))),max(4,(h-2)*s)),Image.Resampling.LANCZOS);patch.paste(n,(s,2*s));a.paste(patch.resize((W,h+4),Image.Resampling.LANCZOS),(x,y-2));return a

def main():
    new.configure();refs=truth();counts=collections.defaultdict(collections.Counter);audit=collections.Counter();times=collections.defaultdict(list);fns={'base':base.predict,'adaptive_coin':new.predict};refs_roi={}
    for k,rf in [('live_dev','highres-live-consensus-reference.json'),('staged','official-consensus-reference.json')]:
        for r in json.loads((D/rf).read_text())['rows']:refs_roi[k,r['source_sha256'],r['field']]=r
    def test(k,n,x,gt):
        out={}
        for name,fn in fns.items():
            t=time.perf_counter_ns();z=fn(x);times[k,n,name].append((time.perf_counter_ns()-t)/1e6);out[name]=z;counts[k,n,name][status(z['fields'][F]['value'],gt)]+=1
        a,b=out.values()
        for f in base.base.FIELDS[:2]:assert a['fields'][f]==b['fields'][f];audit['other_field_exact']+=1
        if a['fields'][F]['value'] is not None:assert a['fields'][F]==b['fields'][F];audit['established_gold_exact']+=1
    for k,rows in datasets().items():
        for i,(im,r) in enumerate(rows):
            gt=refs[k,i][F];test(k,'plain',down(im),gt);test(k,'jpeg73',down(im,True),gt);test(k,'dim70',ImageEnhance.Brightness(down(im,True)).enhance(.7),gt)
            if gt[0]!='agreed_readable' or k!='live_dev':continue
            b=refs_roi[k,r['source_sha256'],F]['rater1_tight_roi_xyxy'];x,y,X,Y=b
            for val in [0,2,7,14,42,86,105,999,1036]:test(k,'synthetic_complete_values',down(synthetic(im,b,val),True),('agreed_readable',val))
            a=im.copy();a.paste(im.crop((X+2,y,X+5,Y)).resize((X-x,Y-y)),(x,y));test(k,'erased_gold',down(a,True),('agreed_hidden',None));area=(x-25,y-3,X+12,Y+4);a=im.copy();a.paste(im.crop((area[0]+86,area[1],area[2]+86,area[3])),area[:2]);test(k,'neighbor_ui_substitution',down(a,True),('agreed_hidden',None))
    print(json.dumps(dict(scope='Earlier nine live-development and sixteen staged old sources 640 derived via plain/JPEG73/dim70; generated complete varied stage-independent gold values and erased/neighbor-UI negatives from two known readable real dev gold crops. No prospectively scored source reopens; source-relative hue/shape and two-threshold complete token plus exact original-source spatial PP. Existing fields untouched. First-call timing descriptive only.',code_sha256=sha(Path(new.__file__)),counts={'/'.join(k):dict(v) for k,v in counts.items()},audit=dict(audit),full_call_ms={'/'.join(k):stat(v) for k,v in times.items()}),indent=2))
if __name__=='__main__':main()
