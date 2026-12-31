"""Conditional indexed-anchor homography stability diagnostic; no mapper change."""
from pathlib import Path
import argparse,hashlib,importlib.util,json,math,sys
import numpy as np
from PIL import Image
HERE=Path(__file__).resolve().parent
MAPPER=HERE.parent/'board_coordinates.py'
PIN='9dc879d8680182d39cad1fb705fa1946983675597e7fe0338a5bf72e9c910732'
RADII=(0.,2.,4.,8.,12.)
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()
def pairs(items):
    d={}
    for k,v in items:need(k not in d,'duplicate JSON key');d[k]=v
    return d
def parse(b):return json.loads(b,object_pairs_hook=pairs,parse_constant=lambda _:(_ for _ in ()).throw(ValueError('nonfinite JSON')))
def mapper():
    need(MAPPER.is_file() and not MAPPER.is_symlink() and sha(MAPPER)==PIN,'existing mapper changed')
    name='leopard_pinned_board_mapper';spec=importlib.util.spec_from_file_location(name,MAPPER)
    m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m
def rmse(x):return float(np.sqrt(np.mean(np.asarray(x,dtype=float)**2)))
def stats(x):
    v=np.asarray(x,dtype=float);need(v.size>0 and np.isfinite(v).all(),'nonfinite geometry metric')
    return {'min':float(v.min()),'median':float(np.median(v)),'max':float(v.max())}
def spread(points):
    a=np.asarray(points,float);s=np.linalg.svd(a-a.mean(axis=0),compute_uv=False)
    need(len(s)==2 and s[0]>0,'degenerate spread')
    return float(s[1]/s[0])
def span(anchors,rows):
    rr=[a['row'] for a in anchors];cc=[a['col'] for a in anchors]
    return len(anchors)>=6 and len(set(rr))>=3 and max(rr)-min(rr)>=(3 if rows==4 else 5) and max(cc)-min(cc)>=5
def alternatives(point,centers,envelope,radius):
    """Intervals on screen nearest-center distance; candidate set is conservative only conditional on supplied envelope."""
    d=np.linalg.norm(centers-np.asarray(point,float),axis=1)
    u=np.asarray(envelope,float)+radius
    need(np.isfinite(d).all() and np.isfinite(u).all() and np.all(u>=0),'invalid conditional distance envelope')
    lo=np.maximum(0.,d-u);hi=d+u
    return set(np.flatnonzero(lo<=float(hi.min())+1e-10).tolist())
def certificate(profile):
    m=mapper();_,dims,viewport=m.canvas_info(profile)
    need(profile.get('orientation_reviewed') is True,'indexed orientation not explicitly reviewed')
    board=profile.get('board')
    # Existing authoritative mapper performs full indexed/withheld validation; no alternative lattice fit.
    g=m.calibrate(board,viewport);rows=g.rows;parity=board['shifted_parity'];fit=[a for a in board['anchors'] if a['role']=='fit'];held=[a for a in board['anchors'] if a['role']=='check']
    fp=lambda a:m.grid_point(a['row'],a['col'],parity)
    toplane=lambda a:np.asarray([fp(x) for x in a],float)
    topix=lambda a:np.asarray([x['px'] for x in a],float)
    centers=g.centers_px;plane=g.centers_plane
    n=len(centers);corners=plane[:,None]+m.HEX_VERTICES[None,:]
    d=np.linalg.norm(centers[:,None]-centers[None,:,:],axis=2);np.fill_diagonal(d,np.inf);spacing=d.min(axis=1)
    need(np.all(spacing>0) and np.isfinite(spacing).all(),'invalid local projected spacing')
    support=np.asarray([g.contains_cell_support(r,c) for r in range(rows) for c in range(m.HEX_COLS)],dtype=bool)
    # Keep original check anchors withheld in every perturbation. Do not fit any check point.
    drifts=[];drop_errors=[];check_rmse=[];failures={}
    for i,a in enumerate(fit):
        sub=fit[:i]+fit[i+1:]
        try:
            need(span(sub,rows),'subset_lacks_distributed_support')
            h=m.fit_homography(toplane(sub),topix(sub))
            denom=np.column_stack((corners.reshape(-1,2),np.ones(n*6)))@h[2]
            need(np.all(denom>1e-10) or np.all(denom< -1e-10),'subset_crosses_projection_horizon')
            px=m.project(h,plane);rowpx=px.reshape(rows,m.HEX_COLS,2)
            need(np.all(np.diff(rowpx[:,:,0],axis=1)>1) and np.all(np.diff(rowpx[:,:,1],axis=0)< -1),'subset_orientation_disagrees')
            drifts.append(np.linalg.norm(px-centers,axis=1))
            drop_errors.append(float(np.linalg.norm(m.project(h,[fp(a)])[0]-np.asarray(a['px']))))
            check_rmse.append(rmse(np.linalg.norm(m.project(h,toplane(held))-topix(held),axis=1)))
        except (ValueError,np.linalg.LinAlgError,ArithmeticError) as e:
            # Don't report raw profile coordinates; only a broad categorical failure.
            k=str(e) if str(e) in ('subset_lacks_distributed_support','subset_crosses_projection_horizon','subset_orientation_disagrees') else 'subset_fit_degenerate'
            failures[k]=failures.get(k,0)+1
    enough=len(drifts)==len(fit);out={
      'scope':'exact manually indexed same-raster static geometry only; no occupancy/identity/owner/native or timing inference',
      'status':'conditional_loo_diagnostic_only' if enough else 'loo_insufficient_supported_subsets',
      'frame_size':dims,'grid_rows':rows,'grid_columns':m.HEX_COLS,'fit_centers':len(fit),'heldback_centers':len(held),
      'fit_row_span':max(a['row'] for a in fit)-min(a['row'] for a in fit),
      'fit_column_span':max(a['col'] for a in fit)-min(a['col'] for a in fit),
      'fit_plane_spread_singular_ratio':spread(toplane(fit)),'fit_screen_spread_singular_ratio':spread(topix(fit)),
      'fit_rmse_px':rmse(g.fit_error_px),'heldback_rmse_px':rmse(g.check_error_px),
      'max_fit_or_heldback_residual_px':float(max(g.fit_error_px.max(),g.check_error_px.max())),
      'mapper_existing_supported_cells':int(support.sum()),'all_projected_cells':n,
      'true_nearest_screen_center_spacing_px':stats(spacing),
      'loo_attempts':len(fit),'loo_valid':len(drifts),'loo_failure_categories':failures,
      'independent_rater_verified':False,'review_anchor_uncertainty_px':None,
      'confidence_or_guaranteed_uncertainty_bound':False,'occupancy_or_absolute_grid_inferred':False}
    if not enough:
        out.update(loo_dropped_anchor_error_px=None,loo_heldback_rmse_px=None,per_cell_max_loo_drift_px=None,
                   conditional_empirical_screen_envelope_px=None,conditional_envelope_over_half_local_spacing_cells=None,conditional_radius_sweep=None)
        return out
    drift=np.max(np.asarray(drifts),axis=0)
    residual=out['max_fit_or_heldback_residual_px']
    # Engineering stress envelope, not a mathematical error bound: empirical center movement + largest residual.
    envelope=drift+residual
    # Artificial midpoints between each supported cell and its nominal nearest supported neighbor.
    # This tests edge ambiguity on the fixed projected lattice, not detected or observed units.
    pairs_mid=set()
    for i in np.flatnonzero(support):
        j=int(np.argmin(d[i]));
        if support[j]:pairs_mid.add(tuple(sorted((int(i),j))))
    candidates=[]
    for r in RADII:
        self_unique=0;self_amb=0;self_not=0;held_unique=0;held_multi=0;held_wrong=0;held_withheld=0
        for i in np.flatnonzero(support):
            c=alternatives(centers[i],centers,envelope,r)
            if c=={int(i)}:self_unique+=1
            elif len(c)>1:self_amb+=1
            else:self_not+=1
        for a in held:
            i=a['row']*m.HEX_COLS+a['col']
            if not support[i]:held_withheld+=1;continue
            c=alternatives(a['px'],centers,envelope,r)
            if c=={i}:held_unique+=1
            elif len(c)>1:held_multi+=1
            else:held_wrong+=1
        mid_multi=sum(len(alternatives((centers[i]+centers[j])/2,centers,envelope,r))>1 for i,j in pairs_mid)
        candidates.append(dict(hypothetical_contact_radius_px=r,supported_center_points=int(support.sum()),
            center_unique_cell_under_envelope=self_unique,center_multi_cell_possible=self_amb,center_other_unique_or_unresolved=self_not,
            heldback_unique_expected_cell=held_unique,heldback_multi_cell_possible=held_multi,heldback_unique_other_or_unresolved=held_wrong,
            heldback_outside_mapper_support=held_withheld,hypothetical_nearest_pair_midpoints=len(pairs_mid),
            hypothetical_midpoints_multi_cell_possible=mid_multi))
    out.update(loo_dropped_anchor_error_px=stats(drop_errors),loo_heldback_rmse_px=stats(check_rmse),per_cell_max_loo_drift_px=stats(drift),
               conditional_empirical_screen_envelope_px=stats(envelope),
               conditional_envelope_over_half_local_spacing_cells=int(np.sum((2*envelope>=spacing)&support)),
               conditional_radius_sweep=candidates,
               conditional_envelope_definition='max center movement from valid leave-one-fit-anchor fits + largest full-fit/withheld residual; then hypothetical point radius; engineering sensitivity only, no asserted true coverage')
    return out
def run(profile,profile_sha,raster):
    need(profile.is_file() and not profile.is_symlink() and 0<profile.stat().st_size<=2_000_000 and sha(profile)==profile_sha,'profile pin mismatch')
    d=parse(profile.read_bytes());need(raster.is_file() and not raster.is_symlink() and 0<raster.stat().st_size<=32*1024*1024,'invalid local raster')
    need(sha(raster)==d['source_sha256'],'exact source hash mismatch')
    with Image.open(raster) as im:
        need(list(im.size)==d['frame_size'],'exact source raster size mismatch')
    z=certificate(d);return z|{'profile_bytes_verified':True,'source_raster_bytes_and_header_dimensions_verified':True,'source_pixels_reannotated':False,'qualification':False}
if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--profile',type=Path,required=True);ap.add_argument('--profile-sha',required=True);ap.add_argument('--raster',type=Path,required=True);ap.add_argument('--private-local',action='store_true',required=True);a=ap.parse_args()
    print(json.dumps(run(a.profile,a.profile_sha,a.raster),indent=2,allow_nan=False))
