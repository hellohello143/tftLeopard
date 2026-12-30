"""Bounded references from documented CommunityDragon exact-patch .glb exports.
No source assets in any release; no audio/video fetch, no training license asserted."""
import concurrent.futures,hashlib,json,struct,urllib.request
from pathlib import Path
root=Path(__file__).resolve().parent;source='https://static.communitydragon.org/tft/19.2/cdragon/models/'
catalog=json.loads((root/'3D-REFERENCE-CATALOG.json').read_text())
chosen=['sett19','senna19','karthus19','syndra19','ahri19','elise19','nidalee19','baronnashor19','elise19_spider','nidalee19_cougar']
rows={}
for row in catalog['rows']:
    for asset in [row['base_model']]+row['alternate_references']:
        if asset['key'] in chosen:rows[asset['key']]=asset|{'canonical_id':row['canonical_id']}
assert set(rows)==set(chosen)
private=root/'private/3d';private.mkdir(exist_ok=True)
def get(key):
    asset=rows[key];fname=asset['file'];assert Path(fname).name==fname and fname.endswith('.glb')
    assert asset['bytes']<6_000_000
    p=private/fname;u=source+fname
    if p.exists():b=p.read_bytes()
    else:
        req=urllib.request.Request(u,headers={'User-Agent':'tftLeopard offline postgame reference pilot'})
        with urllib.request.urlopen(req,timeout=25) as f:b=f.read(6_000_001)
    assert len(b)==asset['bytes']
    magic,version,size=struct.unpack_from('<4sII', b);assert magic==b'glTF' and version==2 and size==len(b)
    jlen,tag=struct.unpack_from('<I4s',b,12);assert tag==b'JSON'
    doc=json.loads(b[20:20+jlen].decode())
    # Only standard mesh/material/image/animation GLTF with embedded images and buffer.
    # Never resolve external resources or fetch linked audio/video.
    assert not any('uri' in x for x in doc.get('images',[])+doc.get('buffers',[]))
    assert not any('audio' in x.lower() for x in doc.get('extensionsUsed',[]))
    p.write_bytes(b)
    return {'key':key,'canonical_id':asset['canonical_id'],'source_url':u,'file':fname,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'mesh_count':len(doc.get('meshes',[])),'animation_count':len(doc.get('animations',[])),'embedded_texture_count':len(doc.get('images',[]))}
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool: out=list(pool.map(get,chosen))
(root/'private/3d-pilot-manifest.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2));print('verified',len(out),'bytes',sum(x['bytes'] for x in out))
