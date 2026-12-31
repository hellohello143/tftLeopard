"""Generated crop-oracle and row coverage check, no game footage."""
from __future__ import annotations
import os
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
import collections,io,json,re,sys,unicodedata,hashlib,time
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import numpy as np
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent));sys.path.insert(0,str(P.parents[2]/'tft-vnext-train/pretrained-ocr'))
import lowres_level_semantic_guard_v2 as original
from medium_probe import Medium
from compact_pp_worker import CompactPPReader
from lowres_localized_level_candidate import source_rows
from lowres_source_v3 import level_rows
WORDS={'en':'Lvl.','tw':'等級','jp':'レベル'}
NEG=('5','Rank 5','XP 5','Lvl. 5/9','等級 5/9','レベル 5/9','ランク 5','經驗值 5','レベル','等級')
FONTS=('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc','/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc')
PAN=(100,310)
def parse(s):
    x=original.parse_label(s)
    if x is not None:return x
    m=re.fullmatch(r'レベル\s*(11|10|[1-9])',unicodedata.normalize('NFKC',s).strip())
    return ('レベル',int(m.group(1))) if m else None

def recognize(reader,crop,parser):
    results=[]
    for r in (Image.Resampling.BILINEAR,Image.Resampling.NEAREST,Image.Resampling.BICUBIC):
        text,conf=reader.read(crop.resize((crop.width*2,crop.height*2),r));results.append((parser(text),conf))
    known={x for x,c in results if x is not None}
    reliable=[x for x,c in results if x is not None and c>=.85]
    return reliable[0] if len(known)==1 and len(reliable)>=2 else None

def translate(b,x,y):return tuple(v+(x if n%2==0 else y) for n,v in enumerate(b))
def contains(a,b):return a[0]<=b[0] and a[1]<=b[1] and a[2]>=b[2] and a[3]>=b[3]
def render(text,fp,height,jpeg,positive):
    font=ImageFont.truetype(fp,48)
    left,top,right,bottom=font.getbbox(text);m=Image.new('L',(right-left+8,bottom-top+8))
    ImageDraw.Draw(m).text((4-left,4-top),text,font=font,fill=255)
    crop_box=m.getbbox();m=m.crop(crop_box);scale=height/m.height
    m=m.resize((max(1,round(m.width*scale)),height),Image.Resampling.LANCZOS)
    # Binary ink threshold of generated pre-compression raster; includes antialiasing.
    ink=m.point(lambda p:255 if p>=48 else 0);b=ink.getbbox()
    x,y=PAN[0]+5,PAN[1]-6;whole=translate(b,x,y)
    digit=None
    if positive:
        # The independently drawn suffix uses the prefix advance in the same
        # high-resolution canvas and the same exact crop+resize geometry.
        pre,value=text.rsplit(' ',1);pre+=' '
        digits=Image.new('L',(right-left+8,bottom-top+8))
        ImageDraw.Draw(digits).text((4-left+font.getlength(pre),4-top),value,font=font,fill=255)
        d=digits.crop(crop_box).resize(m.size,Image.Resampling.LANCZOS).point(lambda p:255 if p>=48 else 0).getbbox()
        if d is None:raise AssertionError('generated digit disappeared')
        digit=translate(d,x,y)
    im=Image.new('RGB',(640,360),(23,31,32));im.paste((232,237,230),(x,y,x+m.width,y+m.height),m)
    if jpeg:
        buf=io.BytesIO();im.save(buf,'JPEG',quality=73);buf.seek(0);im=Image.open(buf).convert('RGB')
    return im,whole,digit
def classify(v,expected):
    if expected is None:return 'withheld' if v is None else 'false_label'
    return 'correct' if v==expected else 'withheld' if v is None else 'other_prefix_same_digit' if v[1]==expected[1] else 'wrong_digit'
def main():
    original.configure()
    tiny=original.pp.pp_reader();medium=CompactPPReader(Medium())
    readers={'tiny':tiny,'medium':medium}
    # Strict vocab capability before visual test; same compact normalization in each.
    s=collections.defaultdict(collections.Counter);cost=collections.defaultdict(list)
    vocab={name:{'symbols':len(r.vocab),'complete_label_vocabulary':{k:all(c in r.vocab for c in w) for k,w in WORDS.items()}} for name,r in readers.items()}
    cases=[(k,w+' '+str(v),(w.casefold().rstrip('.') if k=='en' else w,v),h,fp,jpeg) for k,w in WORDS.items() for v in (5,9,10) for h in (6,8,10) for fp in FONTS for jpeg in (False,True)]
    cases += [('negative',w,None,h,fp,jpeg) for w in NEG for h in (8,10) for fp in FONTS for jpeg in (False,True)]
    for g,t,expected,h,fp,jpeg in cases:
        im,whole,digit=render(t,fp,h,jpeg,expected is not None)
        proposals=level_rows(im,{'panel_origin_xy':[2*v for v in PAN]})+source_rows(im,PAN)
        proposals=list(dict.fromkeys((tuple(a),tuple(b)) for a,b in proposals))
        oracle=(whole[0]-1,whole[1]-1,whole[2]+1,whole[3]+1)
        c=s[g];c['cases']+=1;c['any_row']+=int(bool(proposals));c['whole_ink_covered']+=int(any(contains(b,whole) for a,b in proposals))
        if digit is not None:c['complete_whole_and_digit_covered']+=int(any(contains(b,whole) and contains(a,digit) for a,b in proposals))
        for name,r in readers.items():
            t0=time.perf_counter_ns();out=recognize(r,im.crop(oracle),parse);cost[name].append((time.perf_counter_ns()-t0)/1e6)
            c[name+'_oracle_'+classify(out,expected)]+=1
            if g=='jp' and out is not None:c[name+'_oracle_accepted_new_jp_prefix']+=int(out[0]=='レベル')
            vals={v for a,b in proposals if (v:=recognize(r,im.crop(b),parse)) is not None}
            z=next(iter(vals)) if len(vals)==1 else None
            c[name+'_proposed_'+classify(z,expected)]+=1
            if expected is not None:c[name+'_oracle_correct_without_proposed_correct']+=int(out==expected and z!=expected)
            if expected is not None and z==expected:c[name+'_proposed_correct_and_geometry_complete']+=int(any(contains(b,whole) and contains(a,digit) for a,b in proposals))
    print(json.dumps({'scope':'Self-generated controlled row/label crop diagnostic. No game pixels, model training, gate tuning, or new accuracy qualification. Oracle timings for three magnification reads only; not full-frame.', 'vocabulary':vocab,'counts':dict(s),'oracle_three_views_ms':{k:dict(n=len(v),p50=round(float(np.median(v)),3),p95=round(float(np.quantile(v,.95)),3)) for k,v in cost.items()}},indent=2))
if __name__=='__main__':main()
