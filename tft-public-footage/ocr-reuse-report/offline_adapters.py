"""Original offline-only adaptation of publicly documented OCR ideas; no game capture.
Credits: juliu-afk/tft-copilot @5e6aa4e8 (MIT), HuanNan520/jcc-replay-analyst
@0ab03d50 (MIT), zhansan379/jcc_s18 @5a9be0f4 (MIT). Exact isolated upstream
reference code and licenses are in upstream-reference when fetched.
"""
import math,re,unicodedata,difflib
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from scipy.signal import correlate2d
from scipy.ndimage import maximum_filter
GRAMMAR={
 'stage':r'[1-9]-[1-9]',
 'level':r'(?:[1-9]|10)',
 'gold':r'(?:0|[1-9]\d{0,2})',
 'xp':r'(?:0|[1-9]\d{0,2})/(?:[1-9]\d{0,2})',
 'hp':r'(?:0|[1-9]\d?|100)'
}
def norm(s):return ' '.join(unicodedata.normalize('NFKC',s).casefold().strip().split())
def typed(field,text):
 if field not in GRAMMAR or not re.fullmatch(GRAMMAR[field],text):return None
 if field=='xp':
  a,b=map(int,text.split('/'));return {'current':a,'required':b} if a<=b else None
 return text if field=='stage' else int(text)
def read_after_anchor(tokens,anchor_names,field,*,min_score=.7,min_margin=.30,max_gap_heights=6.):
 """Strict label association on already recognized OCR boxes (no image or remote API).
 Bboxes are source half-open XYXY; require one label, same row, value to its right.
 Distances normalized by text height; multiple plausible unequal candidates abstain.
 """
 names={norm(s) for s in anchor_names}
 clean=[]
 for t in tokens:
  try:
   text=t['text'];x1,y1,x2,y2=t['bbox'];q=float(t['score'])
   if not isinstance(text,str) or not (0<=x1<x2 and 0<=y1<y2) or not math.isfinite(q) or q<min_score or q>1:continue
  except (KeyError,TypeError,ValueError):continue
  clean.append(dict(text=text,bbox=(x1,y1,x2,y2),score=q))
 labels=[t for t in clean if norm(t['text']).rstrip(':') in names]
 if len(labels)!=1:return {'value':None,'reason':'missing_or_ambiguous_anchor','candidates':[]}
 a=labels[0];x1,y1,x2,y2=a['bbox'];h=y2-y1;cy=(y1+y2)/2
 options=[]
 for t in clean:
  if t is a:continue
  v=typed(field,t['text'].strip())
  if v is None:continue
  l,top,right,bottom=t['bbox'];th=bottom-top
  if l<x2 or not (.45<=th/h<=2.2):continue
  dy=abs((top+bottom)/2-cy)/h;dx=(l-x2)/h
  if dy>.6 or dx>max_gap_heights:continue
  cost=dx+2.5*dy+.6*(1-t['score'])
  options.append({'value':v,'bbox':t['bbox'],'ocr_score':t['score'],'cost':cost})
 options.sort(key=lambda x:x['cost'])
 if not options:return {'value':None,'reason':'no_valid_nearby_value','candidates':[]}
 if len(options)>1 and options[1]['cost']-options[0]['cost']<min_margin:return {'value':None,'reason':'ambiguous_nearby_values','candidates':options[:5]}
 return {'value':options[0]['value'],'reason':'candidate_only','candidates':options[:5]}

def match_roster(raw,roster,*,threshold=.86,margin=.12):
 """Explicit catalog lookup. Caller supplies already patch+locale-bound {id,name} rows."""
 if not isinstance(raw,str) or not raw.strip():return {'candidates':[],'id':None,'reason':'empty_ocr'}
 q=norm(raw);seq=[]
 for r in roster:
  if not isinstance(r.get('id'),str) or not isinstance(r.get('name'),str):continue
  n=norm(r['name']);s=difflib.SequenceMatcher(None,q,n).ratio()
  seq.append({'id':r['id'],'name':r['name'],'similarity':s})
 seq.sort(key=lambda x:(-x['similarity'],x['id']))
 if not seq or seq[0]['similarity']<threshold:return {'id':None,'reason':'unmatched','candidates':seq[:5]}
 if len(seq)>1 and seq[0]['similarity']-seq[1]['similarity']<margin:return {'id':None,'reason':'ambiguous_roster_match','candidates':seq[:5]}
 return {'id':seq[0]['id'],'reason':'candidate_only','candidates':seq[:5]}

def score_map(image,template):
 """Normalized cross-correlation at every valid location; no single-best-per-class."""
 image=np.asarray(image,np.float32);t=np.asarray(template,np.float32);h,w=t.shape
 if h>image.shape[0] or w>image.shape[1]:return None
 t=t-t.mean();tn=float(np.sqrt((t*t).sum()))
 if tn<1e-6:return None
 ones=np.ones((h,w),np.float32);n=h*w
 su=correlate2d(image,ones,mode='valid');sq=correlate2d(image*image,ones,mode='valid')
 var=np.maximum(0,sq-su*su/n)
 den=tn*np.sqrt(var);num=correlate2d(image,t,mode='valid')
 return np.divide(num,den,out=np.full_like(num,-1),where=(den>1e-4)&(var/n>.0025))
def iou(a,b):
 x1,y1,x2,y2=a;u1,v1,u2,v2=b
 z=max(0,min(x2,u2)-max(x1,u1))*max(0,min(y2,v2)-max(y1,v1))
 return z/max(1,(x2-x1)*(y2-y1)+(u2-u1)*(v2-v1)-z)
def read_templates(im,templates,field,*,threshold=.93,margin=.035):
 """Original generic template matching smoke implementation (calibrated fixed scale only).
 All local maxima retained; repeated digits allowed; overlap ambiguity fails closed.
 """
 im=np.asarray(im.convert('L'),np.float32)/255.;peaks=[]
 for ch,t in templates:
  h,w=t.shape;sm=score_map(im,t)
  if sm is None:continue
  vv=(sm>=threshold)&(sm==maximum_filter(sm,size=(max(3,h//2),max(3,w//2))))
  yy,xx=np.nonzero(vv)
  for y,x in zip(yy,xx):peaks.append({'char':ch,'score':float(sm[y,x]),'box':(int(x),int(y),int(x+w),int(y+h))})
 if not peaks:return {'value':None,'reason':'no_matching_peaks','candidates':[]}
 peaks.sort(key=lambda r:-r['score']);groups=[]
 for p in peaks:
  overlaps=[g for g in groups if iou(g[0]['box'],p['box'])>=.3]
  if overlaps:
   overlaps[0].append(p)
  else:groups.append([p])
 selected=[]
 for g in groups:
  best=g[0];second=next((q for q in g[1:] if q['char']!=best['char']),None)
  if second and best['score']-second['score']<margin:return {'value':None,'reason':'overlapping_competing_characters','candidates':peaks[:10]}
  selected.append(best)
 selected.sort(key=lambda x:x['box'][0])
 text=''.join(x['char'] for x in selected);v=typed(field,text)
 if v is None:return {'value':None,'reason':'invalid_sequence','candidates':selected}
 # Whole sequence alignment and spacing checks; no insert or deletion to satisfy grammar.
 centers=[(r['box'][1]+r['box'][3])/2 for r in selected]
 if max(centers)-min(centers)>max(3,im.shape[0]*.22):return {'value':None,'reason':'inconsistent_line_geometry','candidates':selected}
 return {'value':v,'reason':'candidate_only','candidates':selected}

def glyph_templates(font_path=None,size=18):
 """Original generic glyphs, not game assets. Exact same-font smoke demonstration."""
 if font_path is None:font_path='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
 font=ImageFont.truetype(str(font_path),size);out=[]
 for ch in '0123456789-':
  bb=font.getbbox(ch);w,h=bb[2]-bb[0],bb[3]-bb[1]
  im=Image.new('L',(w+2,h+2),0);ImageDraw.Draw(im).text((1-bb[0],1-bb[1]),ch,font=font,fill=255)
  out.append((ch,np.asarray(im,np.float32)/255.))
 return out

def compose(text,templates):
 lookup=dict(templates);h=max((a.shape[0] for a in lookup.values()))+6
 pieces=[lookup[ch] for ch in text];w=sum(a.shape[1]+3 for a in pieces)+6
 im=Image.new('L',(w,h),0);x=3
 for a in pieces:
  t=Image.fromarray(np.uint8(np.clip(a,0,1)*255));im.paste(t,(x,(h-t.height)//2));x+=t.width+3
 return im
