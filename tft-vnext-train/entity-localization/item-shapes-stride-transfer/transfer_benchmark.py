"""Larger exact source-safe replication. No dataset rows or images exported."""
from pathlib import Path
import os,sys,json,time,hashlib,collections,subprocess,resource,statistics,cProfile,pstats
from PIL import Image
import numpy as np
from dispatch import item_shapes_dispatch
P=Path(__file__).resolve().parent;E=P.parent;S=E.parent/'modern-global-acquisition';C=P/'private/frozen-cohort.json'
from benchmark import raw_parity,serial

def pin(p,h):
    raw=p.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=h:raise ValueError('version mismatch')
    return raw
def cohort():
    for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):assert os.getenv(k)=='1'
    pin(P/'PROTOCOL.md','65619193fd32bbf096b445195d55c8c6775b43165700a8b4b075097ccbd05a44')
    for rel,h in [('item-shapes-stride/item_shapes_stride.py','09a519b28dc525d06afc44e614ccd762691f16efa20ba7e376f4b0dd521c8344'),('item-shapes-stride/benchmark.py','e908f2133f720af093767ec549bc372cc3339e2a1d18afaa336f6cc2da3b4e69'),('fast-region-proposals/item_shapes.py','bd3e68035d8008ee863839713b7e94e7dfb912f880de28874040ed2ac359f0e1'),('fast-region-proposals/proposals.py','72f1f8b7ca9afeddb25158bde7d3eb0076fdd8b219a6d4c73b529e61ea0d1342')]:pin(E/rel,h)
    rows=json.loads(pin(C,'0e7badb7d3cf2a19265649aa4443bf7dae676e9ec201260d77717a3e493a3c53'))['frames']
    assert len(rows)==len(set(r['sha256'] for r in rows))==45
    old=json.loads(pin(S/'PRIVATE-body-item-sprint-firstreview-frozen.json','2e6a86c1ce4eda6eea1a35bc993cdf2aab2fd4bedec54ad36c273d3f9d0d1010'));prev=json.loads(pin(S/'PRIVATE-editorial-dec31-blind-manual-v1.json','fd2c1722b67c7e9464e72d5ca9f90e408b715d008f41fc54e55a088bf6ea0988'))['frames']
    used={x['source_sha256'] for x in old}|{x['sha256'] for x in prev}
    for r in rows:
      assert r['sha256'] not in used
      manifest=json.loads(pin(S/'private'/r['source_manifest'],r['manifest_sha256']))
      manifest=manifest if isinstance(manifest,list) else manifest.get('rows',manifest.get('sources',manifest.get('frames',[])))
      src=next(x for x in manifest if x['source_file']==Path(r['file']).name and x['source_sha256']==r['sha256'])
      assert src['source_dimensions']==r['size'] and 'private diagnostic' in src['scope'].lower()
      pin(S/'private'/r['file'],r['sha256'])
    return rows
def call(path,arm,cap=64):
    with Image.open(path) as im:return item_shapes_dispatch(im,cap,use_stride=arm=='stride')
def summarize(v):return dict(calls=len(v),p50_ms=round(float(np.median(v)),3),p95_ms=round(float(np.percentile(v,95)),3))
def mem(arm):
    rows=cohort();before=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    first=None;count=0
    for r in rows:
      t=time.perf_counter();v=call(S/'private'/r['file'],arm);d=(time.perf_counter()-t)*1000
      if first is None:first=d
      count+=len(v)
    return dict(frames=len(rows),first_model_call_ms=round(first,3),first_frame_size=rows[0]['size'],pre_loop_peak_rss_kib=before,post_loop_peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,candidate_count=count)
def profile(rows):
    selected={}
    for r in rows:selected.setdefault(tuple(r['size']),r)
    out={}
    for arm in ('baseline','stride'):
      p=cProfile.Profile();p.enable()
      for r in selected.values():call(S/'private'/r['file'],arm)
      p.disable();st=pstats.Stats(p);hot=[]
      for (fn,line,func),v in sorted(st.stats.items(),key=lambda z:-z[1][2])[:12]:
        hot.append(dict(function=func,file=Path(fn).name,own_ms=round(v[2]*1000,3),cumulative_ms=round(v[3]*1000,3),calls=v[1]))
      out[arm]={'total_profile_ms':round(st.total_tt*1000,3),'hot_self_time':hot}
    return out

def run():
    rows=cohort()
    timings=collections.defaultdict(lambda:{a:{'fresh_frame':[],'warm':[]} for a in ('baseline','stride')})
    m=p=n=k=payloads=records=0;modes=collections.Counter();sizes=collections.Counter()
    for idx,r in enumerate(rows):
      path=S/'private'/r['file'];sz='x'.join(map(str,r['size']));sizes[sz]+=1;first={}
      for arm in (('baseline','stride') if idx%2==0 else ('stride','baseline')):
        t=time.perf_counter();first[arm]=call(path,arm);dt=(time.perf_counter()-t)*1000
        for s in ('all',sz):timings[s][arm]['fresh_frame'].append(dt)
      expected=serial(first['baseline']);assert expected==serial(first['stride'])
      payloads+=1;records+=len(first['baseline'])
      with Image.open(path) as im:
        assert list(im.size)==r['size'] and im.mode=='RGB';modes[im.mode]+=1
        a,b,c,d=raw_parity(im);m+=a;p+=b;n+=c;k+=d
        for cap in (0,1,16,32,128):
          x=item_shapes_dispatch(im,cap);y=item_shapes_dispatch(im,cap,use_stride=True);assert serial(x)==serial(y)
          payloads+=1;records+=len(x)
      for rep in range(3):
        for arm in (('baseline','stride') if (idx+rep)%2==0 else ('stride','baseline')):
          t=time.perf_counter();z=call(path,arm);dt=(time.perf_counter()-t)*1000;assert serial(z)==expected
          for s in ('all',sz):timings[s][arm]['warm'].append(dt)
    memout={}
    for arm in ('baseline','stride'):
      result=subprocess.run([sys.executable,'-B',str(Path(__file__).resolve()),'--memory',arm],capture_output=True,text=True,check=True,env=os.environ.copy())
      memout[arm]=json.loads(result.stdout)
    return dict(scope='45 additional retained exact distinct byte-hash developer previews current Set19 context; no label, no inference accuracy or capture-patch qualification; parity and complete per-image geometry timing only',frames=len(rows),size_counts=sizes,source_declared_groups=len(set(x['group'] for x in rows)),acquisition_folders=len(set(Path(x['file']).parent.name for x in rows)),mode_counts=modes,rect_plane_bitwise_matches=m,score_plane_bitwise_matches=p,rectangle_values_bitwise_matches=n,stable_top_indices=k,serialized_payload_matches=payloads,candidate_rows_equal=records,thread_budget=1,timing={s:{a:{ph:summarize(t) for ph,t in z.items()} for a,z in x.items()} for s,x in timings.items()},fresh_process_peak_rss=memout,profile_three_dimensions=profile(rows),default_changed=False,qualified=False)
if __name__=='__main__':
    print(json.dumps(mem(sys.argv[2]) if len(sys.argv)==3 and sys.argv[1]=='--memory' else run(),indent=2))
