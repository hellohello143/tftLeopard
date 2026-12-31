"""Exact 22 disclosed development-raster parity and interleaved timings, aggregate only."""
import cProfile,pstats,hashlib,json,os,sys,time
from pathlib import Path
import numpy as np
from scipy import ndimage as nd
from PIL import Image
from item_shapes_stride import grid,rect_maps,scores,item_shapes_stride
P=Path(__file__).resolve().parent;E=P.parent;S=E.parent/'modern-global-acquisition';F=E/'fast-region-proposals'
sys.path.insert(0,str(F))
from item_shapes import item_shapes,_rect
from proposals import _sat

def pin(p,h):
    raw=p.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=h:raise ValueError('dependency/source version mismatch')
    return raw

def run_file(f,model,cap=64):
    with Image.open(f) as im: return model(im,cap)
def serial(out):return json.dumps(out,separators=(',',':'),sort_keys=True,allow_nan=False)
def bits(a,b,key):
    if a.shape!=b.shape or a.dtype!=b.dtype or a.tobytes()!=b.tobytes():raise AssertionError(key+' differs')
def raw_parity(im):
    w=704;h=round(w*im.height/im.width)
    rgb=np.asarray(im.convert('RGB').resize((w,h),Image.Resampling.BILINEAR),dtype=np.float32)
    lum=rgb@np.array([.299,.587,.114],dtype=np.float32)
    gx=np.max(np.abs(np.diff(rgb,axis=1,prepend=rgb[:,:1])),axis=2)
    gy=np.max(np.abs(np.diff(rgb,axis=0,prepend=rgb[:1,:])),axis=2)
    sx,sy,sl=_sat(gx),_sat(gy),_sat(lum)
    yy,xx=np.mgrid[round(.10*h):round(.80*h):2,round(.08*w):round(.92*w):2]
    maps=0;planes=0;coordinates=0;peaks=0
    for tr in (3,4,5,6,7,8):
        l,t,r,b=xx-tr,yy-tr,xx+tr,yy+tr
        src=[_rect(sx,l-1,t,l+2,b),_rect(sx,r-1,t,r+2,b),_rect(sy,l,t-1,r,t+2),_rect(sy,l,b-1,r,b+2),_rect(sl,l+1,t+1,r-1,b-1),_rect(sl,l-3,t-3,r+3,b+3)]
        alt=rect_maps(sx,sy,sl,grid(w,h),tr)
        for a,z in zip(src,alt):bits(a,z,'rectangle');maps+=1;coordinates+=a.size
        ed=np.stack(src[:4]);sq=np.mean(ed,axis=0)+np.minimum(ed[0],ed[1])*.35+np.minimum(ed[2],ed[3])*.35
        old=sq+.2*np.abs(src[4]-src[5]);new=scores(alt)
        bits(old,new,'score');planes+=1
        mask0=old==nd.maximum_filter(old,size=5);mask1=new==nd.maximum_filter(new,size=5);bits(mask0,mask1,'local maxima')
        i=np.flatnonzero(mask0);j=np.flatnonzero(mask1)
        a=i[np.argsort(-old.ravel()[i],kind='stable')[:92]];z=j[np.argsort(-new.ravel()[j],kind='stable')[:92]]
        bits(a,z,'rank ties');peaks+=len(a)
    return maps,planes,coordinates,peaks

def summary(v):return dict(calls=len(v),median_ms=round(float(np.median(v)),3),p95_ms=round(float(np.percentile(v,95)),3))

def run():
    for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):assert os.getenv(k)=='1'
    pin(P/'PROTOCOL.md','92d1a321b707166b437b2a678c23e6d5974e76c08376f518806e9e2c06849a8b')
    pin(F/'item_shapes.py','bd3e68035d8008ee863839713b7e94e7dfb912f880de28874040ed2ac359f0e1')
    pin(F/'proposals.py','72f1f8b7ca9afeddb25158bde7d3eb0076fdd8b219a6d4c73b529e61ea0d1342')
    prior=json.loads(pin(S/'PRIVATE-body-item-sprint-firstreview-frozen.json','2e6a86c1ce4eda6eea1a35bc993cdf2aab2fd4bedec54ad36c273d3f9d0d1010'))
    recent=json.loads(pin(S/'PRIVATE-editorial-dec31-blind-manual-v1.json','fd2c1722b67c7e9464e72d5ca9f90e408b715d008f41fc54e55a088bf6ea0988'))['frames']
    files=[(S/'private'/x['source_file'],x['source_sha256']) for x in prior]+[(S/'private'/x['source_file'],x['sha256']) for x in recent]
    assert len(files)==len(set(h for _,h in files))==22
    models={'baseline':item_shapes,'stride':item_shapes_stride}
    timings={cohort:{a:{'fresh_frame':[],'warm':[]} for a in models} for cohort in ('all','editorial','prior')}
    m=p=n=k=0;payloads=rows=0
    for idx,(path,digest) in enumerate(files):
      pin(path,digest);cohort='prior' if idx<18 else 'editorial';first={}
      for a in (('baseline','stride') if idx%2==0 else ('stride','baseline')):
        t=time.perf_counter();first[a]=run_file(path,models[a])
        v=(time.perf_counter()-t)*1000
        for c in ('all',cohort):timings[c][a]['fresh_frame'].append(v)
      expected=serial(first['baseline']);assert expected==serial(first['stride'])
      payloads+=1;rows+=len(first['baseline'])
      with Image.open(path) as im:
        a,b,c,d=raw_parity(im);m+=a;p+=b;n+=c;k+=d
        for cap in (0,1,16,32,128):
          out=item_shapes(im,cap);assert serial(out)==serial(item_shapes_stride(im,cap))
          payloads+=1;rows+=len(out)
      for rep in range(3):
        for a in (('baseline','stride') if (idx+rep)%2==0 else ('stride','baseline')):
          t=time.perf_counter();z=run_file(path,models[a]);v=(time.perf_counter()-t)*1000
          assert serial(z)==expected
          for c in ('all',cohort):timings[c][a]['warm'].append(v)
    # Four separate already disclosed recent frames, same model profile with prep+NMS.
    profiles={}
    for name,model in models.items():
      pr=cProfile.Profile();pr.enable()
      for path,digest in files[-4:]:run_file(path,model)
      pr.disable();st=pstats.Stats(pr)
      subtotal={}
      for (file,line,func),v in st.stats.items():
        if func in ('_rect','rect_grid','item_shapes','item_shapes_stride'):
          subtotal[func]=dict(calls=v[1],own_ms=round(v[2]*1000,3),cumulative_ms=round(v[3]*1000,3))
      profiles[name]=dict(total_profile_ms=round(st.total_tt*1000,3),selected=subtotal)
    return dict(scope='Exact CPU geometry output parity; 22 disclosed development rasters, no new recognition/accuracy claim; full file decode and unchanged payload, no default',frames=22,rect_plane_bitwise_matches=m,score_plane_bitwise_matches=p,rectangle_values_bitwise_matches=n,stable_top_indices=k,serialized_payload_matches=payloads,candidate_rows_equal=rows,thread_budget=1,timing={c:{a:{phase:summary(v) for phase,v in z.items()} for a,z in x.items()} for c,x in timings.items()},profile=profiles,qualified=False,default_changed=False)
if __name__=='__main__':print(json.dumps(run(),indent=2))
