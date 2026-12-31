"""Self-generated numeric crop renderer. No game assets."""
from __future__ import annotations
import io,math
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageFilter
import numpy as np
FIELDS=('phase.round_raw','lobby.level','economy.gold')
FONTS={
'train':('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf','/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf','/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf','/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf'),
'calibration':('/usr/share/fonts/truetype/open-sans/OpenSans-Regular.ttf','/usr/share/fonts/truetype/open-sans/OpenSans-Bold.ttf','/usr/share/fonts/truetype/open-sans/OpenSans-BoldItalic.ttf'),
'test':('/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf','/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf','/usr/share/fonts/truetype/noto/NotoSerif-Regular.ttf')}
VOCAB=['']+list('0123456789-,/.?')
TOK={c:i for i,c in enumerate(VOCAB)}
def parse(field,text):
    import re
    s=text.strip()
    if field==FIELDS[0]:return s if re.fullmatch(r'[1-9]-[1-9]',s) else None
    if field==FIELDS[1]:return s if re.fullmatch(r'11|10|[1-9]',s) else None
    if field==FIELDS[2]:return str(int(s.replace(',',''))) if re.fullmatch(r'0|[1-9][0-9]{0,3}|[1-9],[0-9]{3}',s) else None
    raise ValueError('unknown field')
def encode(s):return [TOK.get(c,TOK['?']) for c in s]
def positive(r,f,repeated):
    if f==FIELDS[0]:
        a=int(r.integers(1,10));b=a if repeated else int(r.integers(1,10));return f'{a}-{b}'
    if f==FIELDS[1]:return '11' if repeated else str(int(r.integers(1,12)))
    if repeated:
        digits=int(r.integers(2,5));n=str(int(r.integers(1,10)))*digits
    else:n=str(int(r.integers(0,10**int(r.integers(1,5)))))
    return n[0]+','+n[1:] if len(n)==4 and r.random()<.5 else n
NEG={
FIELDS[0]:('0-3','1/2','3.4','1--2','2','O-3','I-2','S-5','XP'),
FIELDS[1]:('0','12','1/2','1.0','O','I','S','B','XP'),
FIELDS[2]:('00','01','1/5','1,2','1..2','12345','O','I','S','B','XP')}
def draw(r,s,fp,style):
    f=ImageFont.truetype(fp,64)
    if s:
        b=f.getbbox(s);m=Image.new('L',(max(1,b[2]-b[0]+12),max(1,b[3]-b[1]+12)));ImageDraw.Draw(m).text((6-b[0],6-b[1]),s,font=f,fill=255)
        m=m.crop(m.getbbox())
    else:m=Image.new('L',(30,35))
    h=int(r.integers(4,12));w=max(1,round(h*m.width/max(1,m.height)*r.uniform(.68,1.13)))
    # Subpixel placement first on a 4x grid; source pixels remain native small.
    pm=int(r.integers(2,5));vm=int(r.integers(1,4));W=w+2*pm;H=h+2*vm
    big=Image.new('L',(W*4,H*4));mask=m.resize((w*4,h*4),Image.Resampling.LANCZOS)
    big.paste(mask,(pm*4+int(r.integers(-2,3)),vm*4+int(r.integers(-2,3))))
    ink=np.asarray(big.resize((W,H),Image.Resampling.LANCZOS),np.float32)/255
    outline=np.asarray(big.filter(ImageFilter.MaxFilter(7)).resize((W,H),Image.Resampling.LANCZOS),np.float32)/255
    bg=float(r.uniform(12,60));fg=float(r.uniform(138,253))
    x=np.linspace(-1,1,W,dtype=np.float32)[None,:];y=np.linspace(-1,1,H,dtype=np.float32)[:,None]
    arr=bg+r.uniform(-12,12)*x+r.uniform(-10,10)*y
    if r.random()<.45:arr=arr+(np.maximum(0,outline-ink))*r.uniform(8,60)
    arr=arr+ink*(fg-bg)
    arr=arr+r.normal(0,r.uniform(.2,7),(H,W))
    if style=='truncated' and s:
        # A substantial side of the visible token disappears. Train rejection
        # as unknown, not an inferred original value.
        cut=max(1,round(w*r.uniform(.3,.65)))
        if r.random()<.5:arr[vm:vm+h,pm:pm+cut]=bg
        else:arr[vm:vm+h,pm+w-cut:pm+w]=bg
    if style=='object':
        arr=np.full((H,W),bg)+r.normal(0,4,(H,W))
        z=Image.fromarray(np.uint8(np.clip(arr,0,255)));d=ImageDraw.Draw(z)
        for _ in range(3):
            u,U=sorted(r.integers(0,W,size=2));v,V=sorted(r.integers(0,H,size=2))
            d.line((int(u),int(v),int(U),int(V)),fill=int(r.integers(90,240)),width=1)
        arr=np.array(z)
    im=Image.fromarray(np.uint8(np.clip(arr,0,255)))
    if r.random()<.55:im=im.filter(ImageFilter.GaussianBlur(float(r.uniform(.05,.45))))
    if r.random()<.70:
        b=io.BytesIO();im.save(b,'JPEG',quality=int(r.integers(30,96)));b.seek(0);im=Image.open(b).copy()
    return im.convert('RGB')
def dataset(role,n,seed):
    r=np.random.default_rng(seed);out=[];fonts=FONTS[role]
    for i in range(n):
        f=FIELDS[i%3];fp=fonts[int(r.integers(len(fonts)))];kind=(i//3)%12
        if kind<8:
            repeated=kind in (0,1,2);s=positive(r,f,repeated);target=s;truth=parse(f,s);style='repeated' if repeated else 'valid'
        elif kind==8:
            s=NEG[f][int(r.integers(len(NEG[f])))];assert parse(f,s) is None;target=s;truth=None;style='malformed'
        elif kind==9:s=positive(r,f,False);target='?';truth=None;style='truncated'
        elif kind==10:s='';target='';truth=None;style='blank'
        else:s='';target='?';truth=None;style='object'
        out.append((draw(r,s,fp,style),f,truth,encode(target),Path(fp).name,style))
    return out
def prep(im):
    im=im.convert('L');w=min(80,max(1,math.ceil(16*im.width/im.height)))
    a=np.asarray(im.resize((w,16),Image.Resampling.BILINEAR),np.float32)
    lo,hi=np.quantile(a,[.05,.97]);v=np.clip((a-lo)/max(hi-lo,24),0,1)
    x=np.zeros((1,16,80),np.float32);x[0,:,:w]=v;return x
