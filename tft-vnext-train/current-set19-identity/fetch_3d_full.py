"""One-time bounded patch-pinned local 3D reference cache. No audio/video.
Observe documented CommunityDragon fair use, no external URL resolution in GLBs.
Do not publish original or derived game assets. Offline reference recognition only."""
import concurrent.futures,hashlib,json,struct,time,urllib.request,urllib.error
from pathlib import Path
ROOT=Path(__file__).resolve().parent; BASE='https://static.communitydragon.org/tft/19.2/cdragon/models/'
cat=json.loads((ROOT/'3D-REFERENCE-CATALOG.json').read_text())
# Explicit transforms/forms in source docs or canonical model names; no unknown props/hero-augment overrides.
forms={'elise19_spider','nidalee19_cougar','shyvana19_dragon','seraphinerisingstar19','seraphinesuperstar19',
       'sona19_heartsteel','sona19_ionicspark','sona19_kda','sona19_pentakill','sona19_truedamage','rell19_3starhorse'}
base=[];alt=[]
for row in cat['rows']:
    base.append(row['base_model']|{'canonical_id':row['canonical_id'],'reference_category':'base'})
    for v in row['alternate_references']:
        if v['key'] in forms: alt.append(v|{'canonical_id':row['canonical_id'],'reference_category':'named_form_candidate'})
jobs=base+alt;assert len(base)==94 and len(alt)==11
assert sum(x['bytes'] for x in jobs)<150_000_000
cache=ROOT/'private/3d';cache.mkdir(exist_ok=True)
progress=ROOT/'private/3d-full-progress.jsonl'
def get(a):
    fname=a['file'];p=cache/fname;u=BASE+fname
    assert Path(fname).name==fname and fname.endswith('.glb') and a['bytes']<6_000_000
    try:
        if p.exists():b=p.read_bytes();status='cached_validated'
        else:
            for attempt in range(3):
                try:
                    req=urllib.request.Request(u,headers={'User-Agent':'tftLeopard offline postgame visual-reference research (https://github.com/hellohello143/tftLeopard)'})
                    with urllib.request.urlopen(req,timeout=30) as f:b=f.read(6_000_001)
                    status='downloaded';time.sleep(.3);break
                except urllib.error.HTTPError as e:
                    if e.code==404 or e.code not in (429,500,502,503,504) or attempt==2:raise
                    time.sleep(3*(2**attempt))
                except TimeoutError:
                    if attempt==2:raise
                    time.sleep(3*(2**attempt))
        assert len(b)==a['bytes']
        magic,ver,size=struct.unpack_from('<4sII',b);assert magic==b'glTF' and ver==2 and size==len(b)
        jlen,tag=struct.unpack_from('<I4s',b,12);assert tag==b'JSON'
        doc=json.loads(b[20:20+jlen].decode())
        assert not any('uri' in x for x in doc.get('images',[])+doc.get('buffers',[]))
        assert not any('audio' in x.lower() for x in doc.get('extensionsUsed',[]))
        if not p.exists():p.write_bytes(b)
        return {'key':a['key'],'canonical_id':a['canonical_id'],'reference_category':a['reference_category'],'source_url':u,'file':fname,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'mesh_count':len(doc.get('meshes',[])),'animation_count':len(doc.get('animations',[])),'embedded_texture_count':len(doc.get('images',[])),'status':status}
    except Exception as e:return {'key':a['key'],'canonical_id':a['canonical_id'],'reference_category':a['reference_category'],'source_url':u,'error':type(e).__name__+': '+str(e)}
out=[]
with progress.open('w') as log:
    # Two requests at most, exact numbered patch, pause per new request, cache reuse.
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        for row in pool.map(get,jobs):
            out.append(row);log.write(json.dumps(row)+'\n');log.flush()
            if len(out)%10==0 or 'error' in row:print('progress',len(out),'ok',sum('sha256'in r for r in out),'base',sum(r['reference_category']=='base' and 'sha256'in r for r in out),'latest',row['key'],flush=True)
(ROOT/'private/3d-full-manifest.json').write_text(json.dumps(out,indent=2)+'\n')
print('verified',sum('sha256'in r for r in out),'bytes',sum(r.get('bytes',0) for r in out),'errors',[r for r in out if 'error'in r],flush=True)
