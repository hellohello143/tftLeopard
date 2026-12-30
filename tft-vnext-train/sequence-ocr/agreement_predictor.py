"""Optional conservative dual-reader agreement. No learned threshold on historical images."""
import os
os.environ['OMP_THREAD_LIMIT']='1'
import collections,csv,io,re,subprocess
from PIL import Image,ImageOps
from predictor import predict_crop as neural_predict

def tsv(view,vocab,psm):
    o=io.BytesIO();view.save(o,format='PNG')
    p=subprocess.run(['tesseract','stdin','stdout','-l','eng','--psm',str(psm),'-c','tessedit_char_whitelist='+vocab,'tsv'],input=o.getvalue(),capture_output=True,timeout=20)
    if p.returncode:return '',None
    toks=[r for r in csv.DictReader(io.StringIO(p.stdout.decode()),delimiter='\t') if r['level']=='5' and r['text'].strip()]
    return ''.join(r['text'].strip() for r in toks),min((float(r['conf'])/100 for r in toks),default=None)

def stage_tesseract(crop):
    # Unchanged prior development reader: margin removal + actual ink bounding + 3 preprocessing views.
    g=crop.convert('L').crop((4,1,crop.width-5,14))
    lo,hi=sorted(g.tobytes())[g.width*g.height//3],max(g.tobytes())
    norm=g.point(lambda v:max(0,min(255,round(255*(v-lo)/max(1,hi-lo)))))
    tight=norm.point(lambda x:255 if x>95 else 0).getbbox()
    if not tight or tight[2]-tight[0]<5 or tight[3]-tight[1]<3:return None,[]
    g=norm.crop(tight);attempts=[]
    for i,th in enumerate([None,95,128]):
        u=g.resize((g.width*12,round(g.height*6.75)),Image.Resampling.LANCZOS)
        if th is not None:u=u.point(lambda x:255 if x>th else 0)
        u=ImageOps.expand(ImageOps.invert(u),border=12,fill=255)
        for psm in [7,8,13]:
            v,s=tsv(u,'123456789-',psm);attempts.append({'view':i,'psm':psm,'candidate':v,'raw_score':s})
    votes=collections.defaultdict(set)
    for o in attempts:
        if re.fullmatch('[1-9]-[1-9]',o['candidate']) and o['raw_score'] is not None and o['raw_score']>=.65:votes[o['candidate']].add(o['view'])
    return (next(iter(votes)) if len(votes)==1 and len(next(iter(votes.values())))>=2 else None),attempts

def numeric_tesseract(crop,field):
    # Unchanged prior strict four-view prototype; its historical crops are manually localized.
    if field=='lobby.level':crop=crop.crop((15,0,30,crop.height))
    pattern=r'(?:[1-9]|10)' if field=='lobby.level' else r'[0-9]{1,3}'
    groups=collections.defaultdict(list);attempts=[]
    for i,(sx,sy,th,psm) in enumerate([(8,4.5,None,7),(8,4.5,145,8),(12,6.75,None,8),(12,6.75,165,7)]):
        g=ImageOps.autocontrast(ImageOps.invert(ImageOps.grayscale(crop).resize((round(crop.width*sx),round(crop.height*sy)),Image.Resampling.LANCZOS)),cutoff=1)
        if th is not None:g=g.point(lambda x:0 if x<th else 255)
        g=ImageOps.expand(g,25,fill=255)
        actual_psm=10 if field=='lobby.level' and psm==7 else psm
        v,s=tsv(g,'0123456789',actual_psm);attempts.append({'view':i,'psm':actual_psm,'candidate':v,'raw_score':s})
        if re.fullmatch(pattern,v) and s is not None:groups[v].append(s)
    eligible=[v for v,ss in groups.items() if sum(s>=.70 for s in ss)>=2]
    if len(eligible)!=1 or any(v!=eligible[0] and s>=.70 for v,ss in groups.items() for s in ss):return None,attempts
    return int(eligible[0]),attempts

def predict_crop(crop:Image.Image,field:str):
    out=neural_predict(crop,field)
    classical,attempts=stage_tesseract(crop) if field=='phase.round_raw' else numeric_tesseract(crop,field)
    out['neural_value']=out['value']; out['neural_reason']=out['reason']
    out['tesseract_value']=classical;out['tesseract_attempts']=attempts
    out['agreement_policy']='both pre-existing accepted values must match; correlated same-pixel evidence; no new calibration'
    if out['value'] is None or classical is None or out['value']!=classical:
        out['reason']='reader_disagreement_or_abstention';out['value']=None
    else:out['reason']='accepted_reader_agreement'
    return out
