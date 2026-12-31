"""Keep strongest half, then allocate rank slots to less represented screen zones."""
from collections import Counter

def route(candidates,size,cap):
    w,h=size
    if not isinstance(cap,int) or isinstance(cap,bool) or not 1<=cap<=40 or w<=0 or h<=0: raise ValueError('invalid budget or dimensions')
    rows=list(candidates)
    if len(rows)<=cap:return rows
    def zone(c):
        x,y=c['source_ridge_point']
        return (min(3,max(0,int((x*640/w-94)*4/429))),min(2,max(0,int((y*360/h-26)*3/233))))
    zones=[zone(r) for r in rows]
    out=list(range(cap//2));remaining=list(range(cap//2,len(rows)));counts=Counter(zones[i] for i in out)
    while len(out)<cap:
        best=min(remaining,key=lambda i:(counts[zones[i]],i))
        remaining.remove(best);out.append(best);counts[zones[best]]+=1
    return [rows[i] for i in out]
