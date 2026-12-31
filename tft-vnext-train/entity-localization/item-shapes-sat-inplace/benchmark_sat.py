"""Exact SAT allocation parity, 67 retained dev rasters; 45 paired full timing + A/A."""
from pathlib import Path
import hashlib,json,sys,time,collections,cProfile,pstats
import numpy as np
from scipy import ndimage as nd
from PIL import Image
from item_shapes_sat import sat_inplace
from sat_dispatch import item_shapes_sat_dispatch
P=Path(__file__).resolve().parent;E=P.parent;S=E.parent/'modern-global-acquisition';F=E/'fast-region-proposals'
sys.path[:0]=[str(E/'item-shapes-channel-max'),str(E/'item-shapes-stride-transfer'),str(E/'item-shapes-stride'),str(F)]
from transfer_benchmark import cohort
from item_shapes_channels import directional_max
from item_shapes_stride import grid,rect_maps,scores
from proposals import _sat
from benchmark import bits,serial

def pin(path,h):
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=h:raise ValueError('version mismatch')
    return raw

def call(path,arm,cap=64):
    with Image.open(path) as im:return item_shapes_sat_dispatch(im,cap,use_stride=True,use_channels=True,use_sat=arm=='inplace')
def timecall(fn):
    w=time.perf_counter();c=time.process_time();z=fn();cpu=(time.process_time()-c)*1000;wall=(time.perf_counter()-w)*1000
    return z,(cpu,wall)
def stat(q):
    a=np.asarray(q);return dict(calls=len(a),cpu_p50_ms=round(float(np.median(a[:,0])),3),cpu_p95_ms=round(float(np.percentile(a[:,0],95)),3),cpu_total_s=round(float(a[:,0].sum()/1000),3),wall_p50_ms=round(float(np.median(a[:,1])),3),wall_p95_ms=round(float(np.percentile(a[:,1],95)),3))
def paired(a,b):
    d=np.asarray(a)-np.asarray(b)
    return dict(pairs=len(d),cpu_inplace_faster=int((d[:,0]>0).sum()),wall_inplace_faster=int((d[:,1]>0).sum()),median_cpu_delta_ms=round(float(np.median(d[:,0])),3),median_wall_delta_ms=round(float(np.median(d[:,1])),3))
def raw(im):
    w=704;h=round(w*im.height/im.width);rgb=np.asarray(im.convert('RGB').resize((w,h),Image.Resampling.BILINEAR),dtype=np.float32)
    lum=rgb@np.array([.299,.587,.114],dtype=np.float32);a=(directional_max(rgb,1),directional_max(rgb,0),lum)
    assert all(z.flags.c_contiguous and z.dtype==np.float32 and z.shape==(h,w) for z in a)
    O=tuple(_sat(z) for z in a);N=tuple(sat_inplace(z) for z in a)
    for x,y in zip(O,N):
      bits(x,y,'SAT');assert not np.signbit(y[0,:]).any() and not np.signbit(y[:,0]).any()
    planes=vals=peaks=0
    for tr in (3,4,5,6,7,8):
      u=rect_maps(*O,grid(w,h),tr);v=rect_maps(*N,grid(w,h),tr)
      for x,y in zip(u,v):bits(x,y,'rectangle');vals+=x.size
      x=scores(u);y=scores(v);bits(x,y,'score');planes+=1
      i=np.flatnonzero(x==nd.maximum_filter(x,size=5));j=np.flatnonzero(y==nd.maximum_filter(y,size=5));bits(i,j,'maxima')
      q=i[np.argsort(-x.ravel()[i],kind='stable')[:92]];z=j[np.argsort(-y.ravel()[j],kind='stable')[:92]];bits(q,z,'stable top');peaks+=len(q)
    return vals,planes,peaks,sum(z.size for z in O)
def run():
    pin(P/'PROTOCOL.md','62cc1d89deae697677d2728192be8bc4e660c3a11833535f90010ebf0345adb5')
    assert json.loads(pin(P/'PILOT.json','a8835a165e57a31ef61781a187d071b773b9dcc3f57ba2dac0750d19ecf58628'))['continue_to_full']
    pin(E/'item-shapes-channel-max/item_shapes_channels.py','0a768f9fa618d3de2a23fc90f8a4014f69f66022376a84f8f79518fcef40f755')
    pin(E/'item-shapes-channel-max/channel_dispatch.py','6f51fc03a5dce500ac203d8548d14364d33c1139c1edf90a22efd4be0ae5e393')
    pin(P/'item_shapes_sat.py','a1a52dfa7c00a135bea30c0d315f70f56bd4721b878236c9f52cc16b739c7570')
    old=json.loads(pin(S/'PRIVATE-body-item-sprint-firstreview-frozen.json','2e6a86c1ce4eda6eea1a35bc993cdf2aab2fd4bedec54ad36c273d3f9d0d1010'))
    prev=json.loads(pin(S/'PRIVATE-editorial-dec31-blind-manual-v1.json','fd2c1722b67c7e9464e72d5ca9f90e408b715d008f41fc54e55a088bf6ea0988'))['frames']
    more=cohort();paths=[(S/'private'/r['source_file'],r['source_sha256'],False) for r in old]+[(S/'private'/r['source_file'],r['sha256'],False) for r in prev]+[(S/'private'/r['file'],r['sha256'],True) for r in more]
    assert len(paths)==len(set(h for _,h,_ in paths))==67
    counts=collections.Counter();full={'prior':[],'inplace':[]};aa=[];bb=[]
    for i,(path,h,extra) in enumerate(paths):
      pin(path,h)
      with Image.open(path) as im:
        assert im.mode=='RGB'
        vals,planes,peaks,sat=raw(im);counts.update(rectangle_values=vals,score_planes=planes,stable_top_indices=peaks,sat_values=sat)
        for cap in (0,1,16,32,64,128):
          x=item_shapes_sat_dispatch(im,cap,use_channels=True,use_stride=True);y=item_shapes_sat_dispatch(im,cap,use_channels=True,use_stride=True,use_sat=True)
          assert serial(x)==serial(y);counts.update(payloads=1,candidate_rows=len(x))
      if extra:
        v={};outs=[]
        for name in ('A1','A2','A','B') if i%2==0 else ('B','A','A1','A2'):
          z,t=timecall(lambda:call(path,'inplace' if name=='B' else 'prior'));outs.append(serial(z));v[name]=t
        assert len(set(outs))==1
        full['prior'].append(v['A']);full['inplace'].append(v['B']);aa.append(v['A1']);bb.append(v['A2'])
    reps={}
    for r in more:reps.setdefault(tuple(r['size']),S/'private'/r['file'])
    profile={}
    for arm in ('prior','inplace'):
      p=cProfile.Profile();p.enable()
      for path in reps.values():call(path,arm)
      p.disable();st=pstats.Stats(p)
      selected={}
      for (f,line,n),v in st.stats.items():
        if n in ('_sat','sat_inplace','cumsum','pad','_pad_simple'):
          selected[Path(f).name+':'+n]=dict(calls=v[1],own_ms=round(v[2]*1000,3),cumulative_ms=round(v[3]*1000,3))
      hot=[dict(name=n,file=Path(f).name,own_ms=round(v[2]*1000,3)) for (f,line,n),v in sorted(st.stats.items(),key=lambda a:-a[1][2])[:8]]
      profile[arm]=dict(total_ms=round(st.total_tt*1000,3),selected=selected,hot=hot)
    an=np.asarray(aa)-np.asarray(bb)
    return dict(scope='67 already disclosed exact developer rasters, raw/payload parity; paired full CPU/wall on additional 45, no accuracy qualification',frames=67,counts=counts,full_timing={k:stat(v) for k,v in full.items()},full_paired=paired(full['prior'],full['inplace']),AA_noise=dict(pairs=len(an),median_abs_cpu_ms=round(float(np.median(np.abs(an[:,0]))),3),median_abs_wall_ms=round(float(np.median(np.abs(an[:,1]))),3),p95_abs_wall_ms=round(float(np.percentile(np.abs(an[:,1]),95)),3)),five_source_blocks=[paired(full['prior'][i:i+5],full['inplace'][i:i+5]) for i in range(0,45,5)],profile=profile,default_changed=False,qualified=False)
if __name__=='__main__':print(json.dumps(run(),indent=2))
