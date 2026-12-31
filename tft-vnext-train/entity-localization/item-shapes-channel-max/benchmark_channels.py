"""Exact channel gradient preparation parity; aggregate only, no new sources."""
from pathlib import Path
import hashlib,json,sys,time,collections,cProfile,pstats,os
import numpy as np
from scipy import ndimage as nd
from PIL import Image
from channel_dispatch import item_shapes_channel_dispatch
from item_shapes_channels import directional_max
P=Path(__file__).resolve().parent;E=P.parent;S=E.parent/'modern-global-acquisition';F=E/'fast-region-proposals'
sys.path[:0]=[str(E/'item-shapes-stride-transfer'),str(E/'item-shapes-stride'),str(F)]
from transfer_benchmark import cohort
from item_shapes_stride import grid,rect_maps,scores
from proposals import _sat
from benchmark import bits,serial
def pin(path,h):
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=h:raise ValueError('digest mismatch')
    return raw
def calc_old(a):
    return np.max(np.abs(np.diff(a,axis=1,prepend=a[:,:1])),axis=2),np.max(np.abs(np.diff(a,axis=0,prepend=a[:1])),axis=2)
def calc_new(a):return directional_max(a,1),directional_max(a,0)
def call(path,arm,cap=64):
    with Image.open(path) as im:return item_shapes_channel_dispatch(im,cap,use_stride=True,use_channels=arm=='channels')
def timecall(fn):
    w=time.perf_counter();c=time.process_time();z=fn();cpu=(time.process_time()-c)*1000;wall=(time.perf_counter()-w)*1000
    return z,(cpu,wall)
def stat(q):
    a=np.asarray(q);return dict(calls=len(a),cpu_p50_ms=round(float(np.median(a[:,0])),3),cpu_p95_ms=round(float(np.percentile(a[:,0],95)),3),cpu_total_s=round(float(a[:,0].sum()/1000),3),wall_p50_ms=round(float(np.median(a[:,1])),3),wall_p95_ms=round(float(np.percentile(a[:,1],95)),3))
def paired(a,b):
    d=np.asarray(a)-np.asarray(b)
    return dict(pairs=len(d),cpu_channels_faster=int((d[:,0]>0).sum()),wall_channels_faster=int((d[:,1]>0).sum()),median_cpu_delta_ms=round(float(np.median(d[:,0])),3),median_wall_delta_ms=round(float(np.median(d[:,1])),3))
def raw(im):
    w=704;h=round(w*im.height/im.width);rgb=np.asarray(im.convert('RGB').resize((w,h),Image.Resampling.BILINEAR),dtype=np.float32)
    lum=rgb@np.array([.299,.587,.114],dtype=np.float32)
    old=calc_old(rgb);new=calc_new(rgb)
    for a,b in zip(old,new):bits(a,b,'directional map')
    O=tuple(_sat(z) for z in old)+( _sat(lum),);N=tuple(_sat(z) for z in new)+( _sat(lum),)
    for a,b in zip(O,N):bits(a,b,'SAT')
    planes=vals=peaks=0
    for tr in (3,4,5,6,7,8):
      u=rect_maps(*O,grid(w,h),tr);v=rect_maps(*N,grid(w,h),tr)
      for a,b in zip(u,v):bits(a,b,'rectangle');vals+=a.size
      x=scores(u);y=scores(v);bits(x,y,'score');planes+=1
      i=np.flatnonzero(x==nd.maximum_filter(x,size=5));j=np.flatnonzero(y==nd.maximum_filter(y,size=5));bits(i,j,'maxima')
      a=i[np.argsort(-x.ravel()[i],kind='stable')[:92]];b=j[np.argsort(-y.ravel()[j],kind='stable')[:92]];bits(a,b,'stable top indices');peaks+=len(a)
    return rgb,vals,planes,peaks,old[0].size+old[1].size,sum(z.size for z in O)

def run():
    pin(P/'PROTOCOL.md','7a2454a50a7188808c29ff48c5632c3a750fb5abf9e48efb11466f6cf8544eef')
    pin(E/'item-shapes-stride/item_shapes_stride.py','09a519b28dc525d06afc44e614ccd762691f16efa20ba7e376f4b0dd521c8344')
    old=json.loads(pin(S/'PRIVATE-body-item-sprint-firstreview-frozen.json','2e6a86c1ce4eda6eea1a35bc993cdf2aab2fd4bedec54ad36c273d3f9d0d1010'))
    prev=json.loads(pin(S/'PRIVATE-editorial-dec31-blind-manual-v1.json','fd2c1722b67c7e9464e72d5ca9f90e408b715d008f41fc54e55a088bf6ea0988'))['frames']
    more=cohort();paths=[(S/'private'/r['source_file'],r['source_sha256'],False) for r in old]+[(S/'private'/r['source_file'],r['sha256'],False) for r in prev]+[(S/'private'/r['file'],r['sha256'],True) for r in more]
    assert len(paths)==len(set(h for _,h,_ in paths))==67
    counts=collections.Counter();prep={'stride':[],'channels':[]};full={'stride':[],'channels':[]};aa=[];bb=[]
    for i,(path,h,extra) in enumerate(paths):
      pin(path,h)
      with Image.open(path) as im:
        assert im.mode=='RGB'
        rgb,rectvals,planes,peaks,grad,sat=raw(im)
        counts.update(rectangle_values=rectvals,score_planes=planes,stable_top_indices=peaks,directional_values=grad,sat_values=sat)
        for cap in (0,1,16,32,64,128):
          x=item_shapes_channel_dispatch(im,cap,use_stride=True);y=item_shapes_channel_dispatch(im,cap,use_stride=True,use_channels=True)
          assert serial(x)==serial(y);counts.update(payloads=1,candidate_rows=len(x))
        if extra:
          # separately timed edge prep only on same already normalized RGB input
          for j in range(2):
            for a in (('stride','channels') if (i+j)%2==0 else ('channels','stride')):
              z,t=timecall(lambda:calc_old(rgb) if a=='stride' else calc_new(rgb));prep[a].append(t)
      if extra:
        # Frozen one paired full-route call and one stride A/A pair per extra input.
        values={};out=[]
        for name in ('A1','A2','A','B') if i%2==0 else ('B','A','A1','A2'):
          z,t=timecall(lambda:call(path,'channels' if name=='B' else 'stride'));out.append(serial(z));values[name]=t
        assert len(set(out))==1
        full['stride'].append(values['A']);full['channels'].append(values['B']);aa.append(values['A1']);bb.append(values['A2'])
    # Profiling three delivered dimension representatives, separate from timing.
    reps={}
    for r in more:reps.setdefault(tuple(r['size']),S/'private'/r['file'])
    profile={}
    for name in ('stride','channels'):
      p=cProfile.Profile();p.enable()
      for path in reps.values():call(path,name)
      p.disable();ss=pstats.Stats(p)
      selected={func:dict(calls=v[1],own_ms=round(v[2]*1000,3),cumulative_ms=round(v[3]*1000,3)) for (fn,line,func),v in ss.stats.items() if func in ('directional_max','max','diff','<method \'reduce\' of \'numpy.ufunc\' objects>')}
      profile[name]=dict(total_ms=round(ss.total_tt*1000,3),selected=selected)
    an=np.asarray(aa)-np.asarray(bb)
    return dict(scope='67 already disclosed development rasters; bit parity only, no new source or semantic accuracy; 45 additional rasters paired exact timing and A/A',frames=67,counts=counts,prep_timing={k:stat(v) for k,v in prep.items()},full_timing={k:stat(v) for k,v in full.items()},full_paired=paired(full['stride'],full['channels']),prep_paired=paired(prep['stride'],prep['channels']),AA_noise=dict(pairs=len(an),median_abs_cpu_ms=round(float(np.median(np.abs(an[:,0]))),3),median_abs_wall_ms=round(float(np.median(np.abs(an[:,1]))),3),p95_abs_wall_ms=round(float(np.percentile(np.abs(an[:,1]),95)),3)),five_source_blocks=[paired(full['stride'][i:i+5],full['channels'][i:i+5]) for i in range(0,45,5)],profile=profile,default_changed=False,qualified=False)
if __name__=='__main__':print(json.dumps(run(),indent=2))
