"""Offline shop evidence only, not an owned-unit or board-identity detector."""
import argparse, collections, ctypes as ct, ctypes.util, hashlib, json, os, time, unicodedata
from pathlib import Path
import numpy as np
from PIL import Image, ImageOps
from icon_retrieval import ReferenceMatcher
ROOT=Path(__file__).resolve().parent
ACQ=ROOT.parent/'modern-global-acquisition'
def sha(b):return hashlib.sha256(b).hexdigest()
def normalize(s):return ''.join(c for c in unicodedata.normalize('NFKC',s).casefold() if c.isalnum())
def pct(v,p):return float(np.percentile(v,p)) if v else None
class LineOCR:
    """A persistent, single-threaded English engine; reset adaptive state per crop."""
    def __init__(self):
        self.lib=L=ct.CDLL(ctypes.util.find_library('tesseract'))
        ptr,buf,i=ct.c_void_p,ct.c_char_p,ct.c_int
        for name,ret,args in [('TessBaseAPICreate',ptr,[]),('TessBaseAPIInit3',i,[ptr,buf,buf]),('TessBaseAPISetPageSegMode',None,[ptr,i]),('TessBaseAPISetImage',None,[ptr,buf,i,i,i,i]),('TessBaseAPIGetUTF8Text',ptr,[ptr]),('TessDeleteText',None,[ptr]),('TessBaseAPIClear',None,[ptr]),('TessBaseAPIClearAdaptiveClassifier',None,[ptr]),('TessBaseAPIDelete',None,[ptr])]:
            f=getattr(L,name);f.argtypes=args;f.restype=ret
        self.obj=L.TessBaseAPICreate()
        if L.TessBaseAPIInit3(self.obj,None,b'eng')!=0:raise RuntimeError('English OCR traineddata missing')
        L.TessBaseAPISetPageSegMode(self.obj,7)
    def read(self,im):
        im=ImageOps.invert(im.convert('L').resize((im.width*4,im.height*4),Image.Resampling.LANCZOS))
        # Otsu split, classical between-class variance objective; no source-specific threshold.
        h=np.array(im.histogram());prob=h/h.sum();cp=np.cumsum(prob);mom=np.cumsum(prob*np.arange(256))
        v=np.zeros(256);ok=(cp>0)&(cp<1);v[ok]=(mom[-1]*cp[ok]-mom[ok])**2/(cp[ok]*(1-cp[ok]));t=int(v.argmax())
        im=ImageOps.expand(im.point(lambda x:255 if x>t else 0),border=8,fill=255)
        b=im.tobytes();self.lib.TessBaseAPISetImage(self.obj,b,im.width,im.height,1,im.width)
        s=self.lib.TessBaseAPIGetUTF8Text(self.obj)
        try:return ct.string_at(s).decode('utf8','replace').strip() if s else ''
        finally:
            if s:self.lib.TessDeleteText(s)
            self.lib.TessBaseAPIClear(self.obj);self.lib.TessBaseAPIClearAdaptiveClassifier(self.obj)
    def close(self):self.lib.TessBaseAPIDelete(self.obj)
def observe(art,name,matcher,threshold,engine,names):
    # Do not pass truth, occupancy or source group into this path.
    t=time.perf_counter_ns(); p=matcher.predict(art,threshold); ta=time.perf_counter_ns()
    aid=p['canonical_id']; observed=aid; kind='art' if aid else 'abstain'
    raw=None
    if aid is None:
        raw=engine.read(name)
        candidates=names.get(normalize(raw),set())
        top=p['ranked'][0][0]
        if candidates=={top}:observed=top;kind='exact_text_and_art_rank1'
    end=time.perf_counter_ns()
    return dict(art=aid,fused=observed,kind=kind,ocr=raw,art_ms=(ta-t)/1e6,full_ms=(end-t)/1e6)
def inputs():
    freeze=json.loads((ROOT/'INNOVATION-EVIDENCE-FREEZE.json').read_text())['sources']
    groups=[(list(freeze)[0],ACQ/'PRIVATE-penguin-dev-shop-named-cards.json'),(list(freeze)[1],ROOT/'private/mobalytics-shop-labels-frozen.json'),(list(freeze)[2],ROOT/'private/staged-shop-names-frozen.json')]
    for g,p in groups:
        assert sha(p.read_bytes())==freeze[g]
        d=json.loads(p.read_text())
        if g.startswith('penguin'):
            for f in d['rows']:
                path=ACQ/f['source_file'];assert sha(path.read_bytes())==f['source_sha256'];im=Image.open(path).convert('RGB')
                assert list(im.size)==f['dimensions']
                sample=next(s for s in f['slots'] if s['art_roi'])
                offsets=[[a-b for a,b in zip(sample[k],sample['card_roi'])] for k in ('art_roi','printed_name_roi')]
                for s in f['slots']:
                    card=s['card_roi'];art,name=[im.crop([v+o for v,o in zip(card,off)]) for off in offsets]
                    if s['art_roi']:
                        assert sha(art.tobytes())==s['art_pixel_sha256'] and sha(name.tobytes())==s['name_pixel_sha256']
                    yield g,art,name,s['printed_name']
        else:
            for s in d['rows']:
                pf=s.get('source_file',d.get('source_file'));path=ACQ/'private'/pf
                assert sha(path.read_bytes())==s.get('source_sha256',d.get('source_sha256'));im=Image.open(path).convert('RGB')
                l,t,r,b=s.get('bbox',s.get('roi_xyxy'));art=im.crop((l,t,r,b));assert sha(art.tobytes())==s.get('crop_sha256',s.get('crop_rgb_sha256'))
                name=im.crop((l,b-2,l+round(.78*(r-l)),min(im.height,b+round(.29*(b-t)))))
                yield g,art,name,s['name']
def evaluate():
    catalog=json.loads((ROOT/'catalog.json').read_text()); matcher=ReferenceMatcher(catalog,ROOT/'private')
    threshold=json.loads((ROOT/'PUBLIC-REFERENCE-AGGREGATE.json').read_text())['threshold']
    names=collections.defaultdict(set)
    for r in catalog['rows']:names[normalize(r['display_name_en_US'])].add(r['canonical_id'])
    engine=LineOCR();results=collections.defaultdict(list)
    try:
        for g,art,name,label in inputs():
            res=observe(art,name,matcher,threshold,engine,names)
            truth=None if not label else next(iter(names[normalize(label)]))
            if label:assert len(names[normalize(label)])==1
            results[g].append((res,truth))
    finally:engine.close()
    report={}
    for g,l in results.items():
        o={'slots':len(l),'named':sum(bool(t) for _,t in l),'empty':sum(t is None for _,t in l),'ocr_calls':sum(r['ocr'] is not None for r,_ in l)}
        for kind in ('art','fused'):
            o[kind]={'correct_named':sum(t is not None and r[kind]==t for r,t in l),'wrong_named':sum(t is not None and r[kind] not in (None,t) for r,t in l),'false_admit_empty':sum(t is None and r[kind] is not None for r,t in l),'unanswered_named':sum(t is not None and r[kind] is None for r,t in l)}
        for tag in ('art_ms','full_ms'):
            o[tag]={'p50':pct([r[tag] for r,_ in l],50),'p95':pct([r[tag] for r,_ in l],95)}
        o['scope']='Warm per-slot CPU including art matching / optional OCR, excluding load, screenshot decode and localization. Output only describes shop cards.'
        report[g]=o
    return {'source_freeze_sha256':sha((ROOT/'INNOVATION-EVIDENCE-FREEZE.json').read_bytes()),'art_threshold':threshold,'source_groups':report,'holdout_live_19_2_fully_verified_games':0,'promotion':False}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--aggregate',type=Path);a=p.parse_args()
    out=evaluate()
    if a.aggregate:
        with a.aggregate.open('x') as f:f.write(json.dumps(out,indent=2)+'\n')
    print(json.dumps(out,indent=2))
