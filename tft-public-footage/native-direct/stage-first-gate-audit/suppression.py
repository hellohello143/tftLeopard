"""Post-disclosure local stage proposal suppression audit. No policy change."""
import collections,json
from evaluate import *
from PIL import Image
def independent(im,base_out):
    n=new;norm=im.resize((1280,720),Image.Resampling.BILINEAR);old=[];extra=[];cap=False
    for t in n.tracks(im):
        if t['score']<.43:continue
        x,y,X,Y=t['bbox'];s=max(.72,min(1.35,(X-x)/145))
        for layout,cx,cy in [('expanded',x+14*s,y-8.5*s),('collapsed',x-10*s,y+2.5*s)]:
            ct=n.rail_context(im,t,layout)
            if not ct['eligible'] or cy<1.5:continue
            centers=[(cx,cy)]+([(x-20*s,cy)] if layout=='expanded' and X-x<125 else [])
            for cx0,cy0 in centers:
                search=n.bounds(cx0,cy0,33*s,22*s);hints=[n.bounds(cx0+dx*s,cy0+dy*s,w*s,h*s) for dx,dy,w,h in [(0,0,12,7),(-2,0,13,8),(2,0,13,8),(0,-1,14,8),(0,1,14,9)]]
                if search[2]-search[0]<10 or search[3]-search[1]<4:continue
                found=n.candidate_boxes_fast(norm,F,[[2*q for q in b] for b in hints],[2*q for q in search])[:4]
                for b in [n.v2.original_box(z['roi']) for z in found]+hints:
                    if not n.complete_support(im,b) or not n.dash_evidence(im.crop(b)):continue
                    dup=any(n.v2.overlap(b,a)>.88 for a in old)
                    if dup or cap:
                        if b not in old:extra.append((tuple(b),'track_overlap' if dup else 'track_cap'))
                        continue
                    old.append(b)
                    if len(old)>=12:cap=True
    assert old==[p['roi'] for p in n.proposals(im)]
    actual=set(tuple(a) for a in old)
    for o in base_out['fields'][F]['attempts']:
        b=o['roi']
        if not n.complete_support(im,b) or not n.dash_evidence(im.crop(b)):continue
        if any(n.v2.overlap(b,list(a))>.92 for a in actual):
            if tuple(b) not in actual:extra.append((tuple(b),'fixed_overlap'))
        else:actual.add(tuple(b))
    # Only proposals not actually attempted by the frozen policy. This does
    # not add any manual-reference coordinates.
    named={}
    for b,k in extra:
        if b not in actual:named.setdefault(b,k)
    return named
def main():
    new.configure();refs=truth();out=collections.Counter()
    for group,rows in datasets().items():
        for i,(im,r) in enumerate(rows):
            gt=refs[group,i][F]
            if gt[0]!='agreed_readable':continue
            for jpeg in (False,True):
                src=down(im,jpeg);b=new.base.predict(src);z=new.predict(src)
                if z['fields'][F]['value'] is not None:continue
                out['misses']+=1;d=independent(src,b)
                actual={tuple(a['roi']) for a in z['fields'][F]['attempts']}
                for q,k in d.items():
                    if q in actual:continue
                    out[k+'_nonidentical_eligible_suppressed']+=1
                    rd=new.read(src,list(q));v=rd['value']
                    if k=='fixed_overlap' and v is not None and new.linked_rail(src,list(q),new.tracks(src)) is None and not all(x==v for x in rd['fast_views']):v=None
                    out[k+'_'+status(v,gt)]+=1
    print(json.dumps({'scope':'Only old already disclosed six stage misses; unchanged proposal generation and original physical gates. Suppressed distinct rectangles read diagnostically, no operational model or threshold change.','counts':dict(out)},indent=2))
if __name__=='__main__':main()
