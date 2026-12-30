"""Paired frozen V2 vs V3 on prior designated dev and generated stress only."""
from __future__ import annotations
import collections,io,json,time,math
from pathlib import Path
from PIL import Image,ImageEnhance,ImageDraw,ImageFont
import lowres_source_predictor as v2,lowres_source_v31 as v3
from eval_stage_crosscheck import datasets,stat,sha,D,S
from eval_lowres_dev import down,truth,status
F=v2.FIELDS

def recode(im,quality):
    b=io.BytesIO();im.save(b,'JPEG',quality=quality);b.seek(0)
    with Image.open(b) as x:return x.convert('RGB')

def refs_rois():
    out={}
    for k,rf in [('live_dev','highres-live-consensus-reference.json'),('staged','official-consensus-reference.json')]:
        for r in json.loads((D/rf).read_text())['rows']:out[k,r['source_sha256'],r['field']]=r
    return out

def perturb_token(im,b,fmt):
    """Remove leading field glyph, or substitute a generated longer token.
    A fabricated control isn't another image or a real hidden event."""
    q=v2.original_box(b);x,y,X,Y=q;a=im.copy();buf=a.crop((x,max(0,y-2),X,max(1,y-1))).resize((X-x,Y-y));a.paste(buf,(x,y));
    if fmt is None:return a
    wid=max(X-x+4,len(fmt)*4+4);h=Y-y+2;art=Image.new('RGB',(wid*4,h*4),(27,33,36));d=ImageDraw.Draw(art);font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',max(12,int(h*3.2)));bbox=d.textbbox((0,0),fmt,font=font);t=Image.new('RGB',(bbox[2]-bbox[0]+2,bbox[3]-bbox[1]+2),(27,33,36));ImageDraw.Draw(t).text((1-bbox[0],1-bbox[1]),fmt,font=font,fill=(217,218,207));art.paste(t.resize(((wid-2)*4,(h-2)*4),Image.Resampling.LANCZOS),(4,4));a.paste(art.resize((wid,h),Image.Resampling.LANCZOS),(x,y-1));return a

def main():
    assert sha(Path(v2.__file__))=='84ee38e415e4c6bf6309a8086f0e40eb587c13d7098f776ff57b84c9e6f1813e';v3.configure();refs=truth();roi=refs_rois();fns={'v2':v2.predict,'v3':v3.predict};stats=collections.defaultdict(collections.Counter);times=collections.defaultdict(list);items=[];trans=collections.defaultdict(collections.Counter)
    def measure(group,arm,lo,expected,keep=False):
        out={k:fn(lo) for k,fn in fns.items()};sig={k:{f:x['fields'][f]['value'] for f in F} for k,x in out.items()}
        for f,gt in expected.items():
            q={k:status(v[f],gt) for k,v in sig.items()};trans[group,arm][q['v2']+'->'+q['v3']]+=1
            for k,s in q.items():stats[group,arm,k][s]+=1;stats[group,arm,k,f][s]+=1
        if keep:items.append((group,arm,lo,sig))
    for group,rows in datasets().items():
        for i,(im,r) in enumerate(rows):
            lo=down(im);measure(group,'downsampled',lo,refs[group,i],True);measure(group,'jpeg73',down(im,True),refs[group,i],True);measure(group,'jpeg50',recode(lo,50),refs[group,i]);measure(group,'brightness70',ImageEnhance.Brightness(lo).enhance(.7),refs[group,i]);
            if group=='live_dev':
                for f in F[1:]:
                    rr=roi[group,r['source_sha256'],f]
                    if rr['status']!='agreed_readable':continue
                    b=rr['rater1_tight_roi_xyxy'];measure(group,'token_erased',perturb_token(lo,b,None),{f:('agreed_hidden',None)})
                    for val in (['10','11'] if f==F[1] else ['108','1036']):measure(group,'synthetic_longer_token',perturb_token(lo,b,val),{f:('agreed_readable',int(val))})
    for cycle in range(4):
        for j,(group,arm,lo,sig) in enumerate(items):
            for k in list(fns)[::-1] if (j+cycle)%2 else fns:
                t=time.perf_counter_ns();r=fns[k](lo);times[group,arm,k].append((time.perf_counter_ns()-t)/1e6);assert {f:r['fields'][f]['value'] for f in F}==sig[k]
    print(json.dumps(dict(scope='Paired prior nine live dev and 16 staged official 1280-derived 640 rasters, correlated JPEG/brightness variations and synthetic full-token replacement/erasure. No 13 Twitch forward or new held sources accessed. Operational timings include all attempted fields; no disk decode. Generated long tokens are stress controls, not representative screenshots.',code_sha256=sha(Path(v3.__file__)),counts={'/'.join(k):dict(v) for k,v in stats.items()},paired_transitions={'/'.join(k):dict(v) for k,v in trans.items()},warm_full_frame_ms={'/'.join(k):stat(v) for k,v in times.items()}),indent=2))
if __name__=='__main__':main()
