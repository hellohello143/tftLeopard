"""V3.6 paired development regressions + source-local correlated visual stress. Aggregate only."""
from __future__ import annotations
import collections,hashlib,io,json,math,os,time
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageFilter,ImageEnhance
import numpy as np
import roi_panel_guarded_predictor as base
import stage_crosscheck_predictor as guard
import native_direct_predictor as shared
P=Path(__file__).resolve().parent;W=P.parents[1];D=W/'tft-vnext-train/modern-hud-qa/private';S=W/'tft-vnext-train/modern-global-acquisition/private';F='phase.round_raw'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def stat(a):return {'n':len(a),'p50':round(float(np.median(a)),3),'p95_nearest_rank':round(sorted(a)[math.ceil(.95*len(a))-1],3)}
def jpeg(im):
    b=io.BytesIO();im.save(b,'JPEG',quality=44);b.seek(0)
    with Image.open(b) as i:return i.convert('RGB')
def hidden_first(im,b):
    x,y,X,Y=b;a=im.copy();r=min(X,x+int(math.ceil((X-x)*.42)))
    a.paste(im.crop((x,max(0,y-2),r,max(1,y-1))).resize((r-x,Y-y)),(x,y));return a
def synthetic(im,b,value):
    x,y,X,Y=b;w=X-x;h=Y-y;a=im.copy();s=4
    high=Image.new('RGB',(w*s,h*s),(25,32,33));d=ImageDraw.Draw(high)
    font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',int(h*s*.93));bbox=d.textbbox((0,0),value,font=font)
    text=Image.new('RGB',(max(1,bbox[2]-bbox[0]+s),max(1,bbox[3]-bbox[1]+s)),(25,32,33))
    ImageDraw.Draw(text).text((-bbox[0]+2,-bbox[1]+2),value,font=font,fill=(226,229,217))
    high.paste(text.resize((max(2,(w-2)*s),max(2,(h-2)*s)),Image.Resampling.LANCZOS),(s,s));a.paste(high.resize((w,h),Image.Resampling.LANCZOS),(x,y));return a
def datasets():
    out={}
    for n,split,ref in [('live_dev','highres-live-split-freeze.json','highres-live-consensus-reference.json'),('staged','official-staged-split-freeze.json','official-consensus-reference.json')]:
        rr=json.loads((D/split).read_text())['rows'];rr=[r for r in rr if r['partition']=='development'] if n=='live_dev' else rr;assert len(rr)==(9 if n=='live_dev' else 16)
        truth={r['source_sha256']:r for r in json.loads((D/ref).read_text())['rows'] if r['field']==F}
        ss=[]
        for r in rr:
            p=S/r['local_name']
            if not p.is_file():p=next(q for q in (W/'tft-vnext-train').glob('**/'+r['local_name']) if q.is_file() and sha(q)==r['source_sha256'])
            h=r['source_sha256'];assert sha(p)==h;ss.append((Image.open(p).convert('RGB'),truth[h]))
        out[n]=ss
    return out
def classify(v,expected,visibility):
    if visibility=='readable':return 'correct' if v==expected else 'abstain' if v is None else 'wrong'
    if visibility=='hidden':return 'hidden_withheld' if v is None else 'hidden_false'
    return 'excluded'
def main():
    assert sha(P/'stage_crosscheck_predictor.py')=='e9ea3e4236ffbb1870a32843a1f5a4aeab123390167c6b232f70926a80065dd2'
    ds=datasets();mods={'v35':base.predict,'v36':guard.predict};results={};audit=collections.Counter();trans=collections.defaultdict(collections.Counter);timing={}
    def compare(name,im,g,vis,*,all_context=False):
        z={k:fn(im) for k,fn in mods.items()};stats=results.setdefault(name,{k:collections.Counter() for k in mods})
        states={}
        for k,r in z.items():
            states[k]=classify(r['fields'][F]['value'],g,vis);stats[k][states[k]]+=1
        trans[name][states['v35']+' -> '+states['v36']]+=1
        # Diagnostic only, not timed as the operational route: independently
        # test every actual prospective stage region, including non-winners.
        if all_context:
            for a in z['v35']['fields'][F]['attempts']:
                if not a.get('eligible'):continue
                cv=a['readback'].get('value');p=shared.pp_fast(im.crop(a['roi']),F,False)['value']
                if a['readback'].get('method')=='two_sequence_agreement':
                    audit['fast_family_contexts']+=1
                    audit['fast_'+classify(cv,g,vis)+'_pp_'+classify(p,g,vis)]+=1
                audit['all_eligible_contexts']+=1;audit['independent_pp_'+classify(p,g,vis)]+=1
        assert z['v35']['fields']['economy.gold']==z['v36']['fields']['economy.gold']
        assert z['v35']['fields']['lobby.level']==z['v36']['fields']['lobby.level']
    for n,rows in ds.items():
        for i,(im,r) in enumerate(rows):
            g=r['reference_value'];vis={'agreed_readable':'readable','agreed_hidden':'hidden'}.get(r['status'],'excluded');compare(n,im,g,vis,all_context=True)
            if n!='live_dev' or vis!='readable':continue
            for name,fn in [('jpeg_q44',jpeg),('subtle_blur',lambda z:z.filter(ImageFilter.GaussianBlur(.65))),('contrast_low',lambda z:ImageEnhance.Contrast(z).enhance(.7))]:
                compare('correlated_'+name,fn(im),g,vis,all_context=True)
            b=r['rater1_tight_roi_xyxy'];compare('first_digit_removed',hidden_first(im,b),None,'hidden',all_context=True)
            for val in ('2-5','3-5','5-5','6-5','8-5'):
                compare('synthetic_similar_digits',synthetic(im,b,val),val,'readable',all_context=True)
        t={k:[] for k in mods}
        for rep in range(4):
            for i,(im,_) in enumerate(rows):
                for k in list(mods)[::-1] if (i+rep)%2 else mods:
                    a=time.perf_counter_ns();mods[k](im);t[k].append((time.perf_counter_ns()-a)/1e6)
        timing[n]={k:stat(v) for k,v in t.items()}
    print(json.dumps(dict(scope='Only prior nine real preview development sources and 16 staged official illustrations, plus correlated edits on eight known live stage tokens. Not a new lockbox. Erased digits and overwritten similar digits are fabricated controls, not real hidden frames. All-context PP audit is a candidate-level, nonindependent diagnostic, not part of operational timing. Timings include all normal stage/level/gold and panel work; no disk/video decode. No new three/six images or reserved Penguin sources opened.',code_sha256=sha(P/'stage_crosscheck_predictor.py'),results={n:{k:dict(v) for k,v in counts.items()} for n,counts in results.items()},paired_transitions={n:dict(c) for n,c in trans.items()},all_context_ocr_audit=dict(audit),full_frame_timing_ms=timing),indent=2))
if __name__=='__main__':main()
