"""Bounded source row hypotheses, independent from OCR and locale."""
from __future__ import annotations
import numpy as np

def runs(indices):
    out=[]
    for n in map(int,indices):
        if not out or n!=out[-1][-1]+1:out.append([])
        out[-1].append(n)
    return out

def proposals(im,pan):
    if im.mode!='RGB' or im.size!=(640,360):return []
    x,y=pan;x0=max(0,x-6);x1=min(640,x+54);y0=max(0,y-13);y1=min(360,y+13)
    a=np.asarray(im.crop((x0,y0,x1,y1)),dtype=np.int16)
    mean=a.mean(2);sat=a.max(2)-a.min(2)
    lo=(mean>=80)&(sat<65);hi=(mean>=145)&(sat<65)
    out=[]
    for ys in runs(np.flatnonzero(hi.sum(1)>=2)):
        if not 3<=len(ys)<=10:continue
        t,b=max(0,ys[0]-1),min(lo.shape[0],ys[-1]+2)
        cols=np.flatnonzero(lo[t:b].any(0))
        if len(cols)<3:continue
        l,R=int(cols[0]),int(cols[-1])+1
        if l<2 or R+2>lo.shape[1] or R-l>52:continue
        gr=runs(np.flatnonzero(hi[ys[0]:ys[-1]+1].any(0)))
        if len(gr)<2:continue
        for j in range(len(gr)-1,max(0,len(gr)-3),-1):
            L=gr[j][0];prev=gr[j-1][-1];gap=L-prev-1
            if not(1<=gap<=8 and 2<=R-L<=12 and 5<=L-l and 6<=L+x0-x<=42):continue
            if L<l+1:continue
            d=[x0+L-1,y0+t,min(x1,x0+R+1),y0+b]
            full=[x0+l-1,y0+t,min(x1,x0+R+1),y0+b]
            if (d,full) not in out:out.append((d,full))
            if len(out)==3:return out
    return out

def merged(old,new):
    return [(list(a),list(b)) for a,b in dict.fromkeys((tuple(d),tuple(f)) for d,f in old+new)]
