"""Locale stress test with fonts and known old-development background plates only."""
import collections,json,time
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from eval_stage_crosscheck import datasets,sha,stat,D
from eval_lowres_dev import truth,status,down
import lowres_level_semantic_guard_v2 as new
from lowres_localized_level_candidate import base,F
FONT='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
LATIN='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
CASES={'en':'Lvl','es':'Nivel','pt':'Nível','fr':'Niv.','de':'Stufe','cn':'等级','tw':'等級','jp':'レベル','kr':'레벨','ru':'Уровень','negative_xp':'XP','negative_rank':'Rank','negative_timer':'Time','negative_gold':'Gold','negative_shop':'Shop'}
def insert(im,box,text,script):
    x,y,X,Y=box;h=Y-y;W=max(66,X-x+14);s=3
    a=im.copy();d=ImageDraw.Draw(a);d.rectangle((x-3,y-2,x+W,y+h+2),fill=(23,31,32))
    fp=FONT if script in ('cn','tw','jp','kr') else LATIN
    font=ImageFont.truetype(fp,round(h*s*.98));bb=font.getbbox(text);patch=Image.new('RGB',(max(8,bb[2]-bb[0]+s*2),max(8,bb[3]-bb[1]+s*2)),(23,31,32));ImageDraw.Draw(patch).text((-bb[0]+s,-bb[1]+s),text,font=font,fill=(231,235,228))
    w=min(W,max(12,round(patch.width/s)));hh=h+2;a.paste(patch.resize((w,hh),Image.Resampling.LANCZOS),(x,y-1));return a
def main():
    new.configure();refs=truth();counts=collections.defaultdict(collections.Counter);audit=collections.Counter();times=collections.defaultdict(list);fns={'base':base.predict,'semantic_guard':new.predict}
    refroi={}
    for k,rf in [('live_dev','highres-live-consensus-reference.json'),('staged','official-consensus-reference.json')]:
        for r in json.loads((D/rf).read_text())['rows']:refroi[k,r['source_sha256'],r['field']]=r
    def test(k,n,im,gt):
        a={}
        for name,fn in fns.items():
            t=time.perf_counter_ns();z=fn(im);times[k,n,name].append((time.perf_counter_ns()-t)/1e6);a[name]=z;counts[k,n,name][status(z['fields'][F]['value'],gt)]+=1
        b,c=a.values()
        for field in (base.base.FIELDS[0],base.base.FIELDS[2]):assert b['fields'][field]==c['fields'][field];audit['other_field_exact']+=1
        if b['fields'][F]['value'] is not None:
            if b['fields'][F]['value']==c['fields'][F]['value']:audit['existing_level_preserved']+=1
            elif c['fields'][F]['value'] is None:audit['existing_level_withheld']+=1
            else:raise AssertionError('guard overwrote admitted digit')
    for k,rows in datasets().items():
        for i,(im,r) in enumerate(rows):
            gt=refs[k,i][F];test(k,'plain',down(im),gt);test(k,'jpeg73',down(im,True),gt)
            if gt[0]!='agreed_readable' or k!='live_dev':continue
            # Real previous label region derived from manual numeral bbox plus
            # source-language label left extent; original unrelated pixels untouched.
            x,y,X,Y=refroi[k,r['source_sha256'],F]['rater1_tight_roi_xyxy'];b=(x-31,y-1,X,Y+1)
            for lang,word in CASES.items():
                for n in (5,9,10):
                    expected=('agreed_hidden',None) if lang.startswith('negative') else ('agreed_readable',n)
                    a=insert(im,b,word+' '+str(n),lang)
                    test(k,'generated_'+lang,down(a,True),expected)
    print(json.dumps(dict(scope='All nine prior native live-development and sixteen staged references plain and JPEG73 downsamples. Two older true level plate backgrounds, nine language families and five non-level lexeme negatives, three values each, all inserted text fabricated. No prospectively scored data reopened. Unsupported glyph families remain explicit. No promotion or locale-generalization claim.',code_sha256=sha(Path(new.__file__)),counts={'/'.join(k):dict(v) for k,v in counts.items()},audit=dict(audit),full_call_ms={'/'.join(k):stat(v) for k,v in times.items()}),indent=2))
if __name__=='__main__':main()
