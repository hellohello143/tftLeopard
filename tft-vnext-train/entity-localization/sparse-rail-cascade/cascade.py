"""Conservative diagnostic fallback adds at most four previously absent candidate boxes."""
def expand(primary,rail_fn,*,scene_verified_board=False):
    base=[list(x) for x in primary]
    if not scene_verified_board or len(base)>2:return base,False
    from math import isfinite
    def iou(x,y):
        ix=max(0,min(x[2],y[2])-max(x[0],y[0]))*max(0,min(x[3],y[3])-max(x[1],y[1]))
        ar=(x[2]-x[0])*(x[3]-x[1])+(y[2]-y[0])*(y[3]-y[1])-ix
        return ix/ar if ar>0 else 0
    used=0
    for bb in rail_fn():
        if len(bb)!=4 or not all(isfinite(v) for v in bb) or bb[2]<=bb[0] or bb[3]<=bb[1]: continue
        if all(iou(bb,x)<.48 for x in base):
            base.append(list(bb));used+=1
        if used>=4:break
    return base,True
