"""Generated robust local hex registration; supplied coordinates only, no footage."""
import argparse,hashlib,json,math,sys,time
from pathlib import Path
import numpy as np
PIN='75c3a1bb84585229fa4c13ace9d34a0012a956fa1be6b88126bbae6c9115665e'
FAMILIES=['full_clean','partial_clean','full_fit_outliers','partial_fit_outliers',
          'wrong_check','random_nonboard','coherent_shift']
TOL=4.0

def hull(ps):
 p=sorted(set(map(tuple,ps)))
 def cross(o,a,b):return float((a[0]-o[0])*(b[1]-o[1])-(a[1]-o[1])*(b[0]-o[0]))
 low=[];high=[]
 for v in p:
  while len(low)>=2 and cross(low[-2],low[-1],v)<=1e-10:low.pop()
  low.append(v)
 for v in reversed(p):
  while len(high)>=2 and cross(high[-2],high[-1],v)<=1e-10:high.pop()
  high.append(v)
 return np.asarray(low[:-1]+high[:-1],float)

def contains(poly,points):
 e=np.roll(poly,-1,axis=0)-poly;d=points[...,None,:]-poly
 cross=e[:,0]*d[...,1]-e[:,1]*d[...,0]
 return np.all(cross>=-1e-9,axis=(-1,-2))

def robust(loc,board,view):
 def fail(msg):raise ValueError(msg)
 fit=[a for a in board['anchors'] if a['role']=='fit'];chk=[a for a in board['anchors'] if a['role']=='check']
 if len(fit)<6 or len(chk)<4:return None
 parity=board['shifted_parity'];rows=board['rows']
 def plane(aa):return np.asarray([loc.grid_point(a['row'],a['col'],parity) for a in aa])
 x,y=plane(fit),np.asarray([a['px'] for a in fit],float)
 u,v=plane(chk),np.asarray([a['px'] for a in chk],float)
 if len(hull(u))<3 or min(np.ptp(u,axis=0))<.8:return None
 if len(hull(x))<3:return None
 rng=np.random.default_rng(183026);subsets=[np.arange(len(x))]
 subsets.extend(rng.choice(len(x),6,replace=False) for _ in range(48))
 options=[]
 for idx in subsets:
  try:
   h=loc.fit_homography(x[idx],y[idx]);d=np.linalg.norm(loc.project(h,x)-y,axis=1)
  except (ValueError,np.linalg.LinAlgError):continue
  mask=d<=TOL;n=int(mask.sum())
  if n>=max(6,math.ceil(.7*len(x))):
   options.append((n,-float(np.sqrt(np.mean(d[mask]**2))),mask))
 if not options:return None
 mask=max(options,key=lambda a:a[:2])[2]
 try:
  H=loc.fit_homography(x[mask],y[mask]);ef=np.linalg.norm(loc.project(H,x[mask])-y[mask],axis=1)
  ec=np.linalg.norm(loc.project(H,u)-v,axis=1)
  if max(ef.max(),ec.max())>TOL or np.sqrt(np.mean(ec**2))>3.12:return None
  if min(np.ptp(x[mask],axis=0))<1.5:return None
  hpoly=hull(x[mask])
  if len(hpoly)<3:return None
  centers=np.asarray([loc.grid_point(r,c,parity) for r in range(rows) for c in range(7)])
  corners=centers[:,None]+loc.HEX_VERTICES[None]
  hcoords=np.column_stack((corners.reshape(-1,2),np.ones(len(centers)*6)))@H[2]
  if not (np.all(hcoords>1e-10) or np.all(hcoords<-1e-10)):return None
  pix=loc.project(H,centers); gridpx=pix.reshape(rows,7,2)
  if not (np.all(np.diff(gridpx[:,:,0],axis=1)>1) and np.all(np.diff(gridpx[:,:,1],axis=0)<-1)):return None
  polygons=loc.project(H,corners).reshape(-1,6,2)
  support=contains(hpoly,corners)&np.asarray([all(loc.in_view(p,view) for p in poly) for poly in polygons])
  if not support.any():return None
  grid=loc.HexMap(H,np.linalg.inv(H),centers,pix,polygons,tuple(view),rows,(0,rows-1,0,6),
                  ef,ec,TOL,max(1.,float(ef.max()),float(ec.max())))
  grid.contains_cell_support=lambda r,c:bool(support[r*7+c])
  return grid
 except (ValueError,np.linalg.LinAlgError):return None

def homography(rng,kind):
 if kind=='dev':
  return np.array([[rng.uniform(71,103),rng.uniform(9,32),rng.uniform(260,360)],
                   [rng.uniform(-2,3),rng.uniform(-43,-25),rng.uniform(510,610)],
                   [rng.uniform(-.002,.004),rng.uniform(.025,.072),1.]])
 # Distinct four-corner solve from independent sampled trapezoid quadrilateral.
 x=np.array([[0,0],[7,0],[7,3.0],[0,3.0]],float)
 y=np.array([[rng.uniform(180,330),rng.uniform(570,650)],
             [rng.uniform(880,1090),rng.uniform(575,654)],
             [rng.uniform(790,960),rng.uniform(300,405)],
             [rng.uniform(290,450),rng.uniform(295,415)]])
 eq=[];b=[]
 for (a,c),(u,v) in zip(x,y):
  eq.append([a,c,1,0,0,0,-u*a,-u*c]);b.append(u)
  eq.append([0,0,0,a,c,1,-v*a,-v*c]);b.append(v)
 return np.r_[np.linalg.solve(eq,b),1].reshape(3,3)

def fixture(loc,rng,kind,case):
 H=homography(rng,kind); parity=int(rng.integers(0,2))
 actual=lambda r,c:loc.grid_point(r,c,parity)
 label_offset=1 if case=='coherent_shift' else 0
 cols=list(range(2,6)) if case.startswith('partial') else list(range(6 if label_offset else 7))
 cells=[(r,c) for r in range(4) for c in cols]
 coord=lambda r,c:actual(r,c+label_offset)
 # Full captured viewport or partial viewport around supplied visible grid rectangle.
 if case.startswith('partial'):
  p=np.array([coord(r,c) for r,c in cells]);corn=loc.project(H,(p[:,None]+loc.HEX_VERTICES).reshape(-1,2))
  lo=np.maximum([0,0],np.floor(corn.min(0)-2));hi=np.minimum([1280,720],np.ceil(corn.max(0)+2));view=tuple(np.r_[lo,hi].tolist())
 else:view=(0.,0.,1280.,720.)
 corners=[(0,cols[0]),(0,cols[-1]),(3,cols[0]),(3,cols[-1])]
 other=[rc for rc in cells if rc not in corners]
 order=rng.permutation(len(other)).tolist()
 fit=corners+[other[i] for i in order[:6]]
 check=[other[i] for i in order[6:11]]
 anchor=[]
 for role,subset in [('fit',fit),('check',check)]:
  for r,c in subset:
   p=loc.project(H,[coord(r,c)])[0]+rng.normal(0,.45 if kind=='dev' else .85,2)
   anchor.append(dict(row=r,col=c,px=p.tolist(),role=role,evidence='reviewed_hex_center'))
 if case.endswith('fit_outliers'):
  for i in rng.choice(len(fit),2,replace=False):
   anchor[i]['px']=(np.asarray(anchor[i]['px'])+rng.choice([-1,1],2)*rng.uniform(18,35,2)).tolist()
 if case=='wrong_check':anchor[len(fit)]['px'][0]+=40
 if case=='random_nonboard':
  for a in anchor:a['px']=[float(rng.uniform(view[0]+10,view[2]-10)),float(rng.uniform(view[1]+10,view[3]-10))]
 board=dict(rows=4,shifted_parity=parity,anchors=anchor)
 # Visible positions are generated independent of fit/check selection.
 # The coherent-shift case's actual truth uses c+1, not mislabeled input c.
 obs=[];truth=[]
 for i in rng.choice(len(cells),8,replace=False):
  r,c=cells[int(i)];true=(r,c+label_offset)
  point=np.array(coord(r,c))+rng.uniform(-.12,.12,2)
  px=loc.project(H,[point])[0]+rng.normal(0,.35,2)
  if not loc.in_view(px,view):continue
  obs.append(dict(observation_id=str(len(obs)),point_xy_px=px.tolist(),uncertainty_px=1.25,
                  anchor_kind='reviewed_contact',region_hint='board',contact_visible='yes',
                  motion_state='stationary'))
  truth.append(None if case=='random_nonboard' else true)
 # Observed negative controls: boundary midpoint, dragged and hidden. No fabricated hidden point.
 mid=(np.array(coord(1,cols[1]))+np.array(coord(1,cols[2])))/2
 for typ,point,visible,motion in [('boundary',loc.project(H,[mid])[0].tolist(),'yes','stationary'),
                                 ('dragged',loc.project(H,[coord(2,cols[1])])[0].tolist(),'yes','dragged'),
                                 ('hidden',None,'no','unknown')]:
  o=dict(observation_id=typ,region_hint='board',contact_visible=visible,motion_state=motion)
  if point is not None:o.update(point_xy_px=point,uncertainty_px=1.25,anchor_kind='reviewed_contact')
  obs.append(o);truth.append(None)
 return board,view,H,obs,truth

def main():
 a=argparse.ArgumentParser(description=__doc__);a.add_argument('--board-dir',type=Path,required=True);a.add_argument('--out',type=Path,required=True);p=a.parse_args()
 if p.out.exists():raise ValueError('refuse overwrite')
 if hashlib.sha256((p.board_dir/'board_coordinates.py').read_bytes()).hexdigest()!=PIN:raise ValueError('source pin mismatch')
 sys.path.insert(0,str(p.board_dir.resolve()));import board_coordinates as loc
 result={'scope':'generated supplied-coordinate geometry only; no actual gameplay/anchor/contact detection; no deployment/ownership/occupancy claims',
         'source_pin':PIN,'current_commit':'327bfee656ef8ca7f9cb35b70f38f279f31ffbbf',
         'fixed_tolerance_px':TOL,'subset_trials':48,'conditions':{}}
 for kind,n,seed in [('dev',20,1831100),('heldout',40,1832200)]:
  rng=np.random.default_rng(seed);result['conditions'][kind]={}
  for case in FAMILIES:
   stats={k:dict(reg_accepted=0,correct=0,wrong=0,abstain=0,visible=0,negative=0,negative_false=0,
                 supported_cells=[],rmse=[],ms=[]) for k in ('baseline','robust_local')}
   for i in range(n):
    board,view,H,obs,truth=fixture(loc,rng,kind,case)
    for arm in ('baseline','robust_local'):
     start=time.perf_counter_ns()
     try:grid=loc.calibrate(board,view) if arm=='baseline' else robust(loc,board,view)
     except (ValueError,np.linalg.LinAlgError):grid=None
     # Use unchanged real contact uncertainty mapper. No ownership/deployment context.
     got=[loc.map_point(o,loc.pixel_anchor(o,[1280,720]),grid,[],view,'unknown','unknown') for o in obs]
     stats[arm]['ms'].append((time.perf_counter_ns()-start)/1e6)
     d=stats[arm]
     if grid is not None:
      d['reg_accepted']+=1
      supported=[grid.contains_cell_support(r,c) for r in range(4) for c in range(7)]
      d['supported_cells'].append(int(sum(supported)))
      # True field reference, no oracle used in prediction.
      if any(supported):
       pixels=loc.project(H,grid.centers_plane)
       d['rmse'].append(float(np.sqrt(np.mean(np.linalg.norm(pixels[supported]-grid.centers_px[supported],axis=1)**2))))
     for o,t,g in zip(obs,truth,got):
      cell=g['cell'];q=(cell['screen_row'],cell['screen_col']) if cell else None
      assert g['deployment_rc'] is None
      if t is None:
       d['negative']+=1;d['negative_false']+=int(q is not None)
      else:
       d['visible']+=1
       if q is None:d['abstain']+=1
       elif q==t:d['correct']+=1
       else:d['wrong']+=1
   for d in stats.values():
    d['registered_rmse_median_max_px']=None if not d['rmse'] else [float(np.median(d['rmse'])),float(max(d['rmse']))]
    d['supported_cells_mean']=None if not d['supported_cells'] else float(np.mean(d['supported_cells']))
    d['p50_p95_ms']=np.percentile(d['ms'],[50,95]).tolist()
    d['reg_withheld']=n-d['reg_accepted'];del d['rmse'],d['supported_cells'],d['ms']
   result['conditions'][kind][case]={'scenes':n,'results':stats}
   print(kind,case,{k:(v['reg_accepted'],v['correct'],v['wrong'],v['negative_false'],v['visible']) for k,v in stats.items()},flush=True)
 with p.out.open('x') as f:json.dump(result,f,indent=2,allow_nan=False);f.write('\n')

if __name__=='__main__':main()
