"""Build factual Set19 unit-to-trait mapping from pinned Riot IDs and documented
CommunityDragon champion keys. Do not invent count semantics or live state."""
from pathlib import Path
import re,json,hashlib,urllib.request
ROOT=Path(__file__).resolve().parent
p=ROOT/'private/official-traits-16.24.1.json';u='https://ddragon.leagueoflegends.com/cdn/16.24.1/data/en_US/tft-trait.json'
if p.exists():b=p.read_bytes()
else:
    with urllib.request.urlopen(u,timeout=20) as f:b=f.read(2_000_001)
    assert len(b)<2_000_001;p.write_bytes(b)
d=json.loads(b);assert d['version']=='16.24.1'
cat=json.loads((ROOT/'3D-REFERENCE-CATALOG.json').read_text())
def key(id):return re.sub('19','',id.removeprefix('DA_')).casefold()
traitkeys={t for r in cat['rows'] for t in r['traits']}; official={key(k):v for k,v in d['data'].items()}
assert traitkeys<=set(official) and len(official)==50
rows=[]
for k,v in sorted(official.items()):
    ids=[r['canonical_id'] for r in cat['rows'] if k in r['traits']]
    variable=('collab'==k or k.startswith('seraphine_') or k=='sona_uniquetrait' or k=='mysticinstrument')
    rows.append({'trait_key':k,'official_trait_id':v['id'],'display_name_en_US':v['name'],'canonically_associated_ids':ids,'context_variable_or_progression':variable,'count_semantics':'not_verified_by_this_catalog; caller must establish exact unit-count evidence, not breakpoint/stars'})
report={'patch':'19.2','riot_data_dragon':'16.24.1','official_trait_count':len(rows),'assigned_trait_keys':len(traitkeys),'canonical_units':len(cat['rows']),'official_trait_source':u,'official_trait_source_sha256':hashlib.sha256(b).hexdigest(),'unit_trait_mapping_source':cat['sources']['champions'],'scope':'Factual static membership and localized trait names only; no hidden trait state, emblems, augments or game observations inferred. Dynamic Collab/progression and producer forms may change traits.','rows':rows}
(ROOT/'TRAIT-CATALOG.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n');print({k:v for k,v in report.items()if k!='rows'})
