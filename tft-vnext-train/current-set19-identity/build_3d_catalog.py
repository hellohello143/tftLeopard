"""Create patch-pinned 3D reference mapping from documented CommunityDragon catalogs.
Model files / source bytes remain private; don't imply CommunityDragon grants Riot IP rights."""
import collections,hashlib,json
from pathlib import Path
root=Path(__file__).resolve().parent
models_path=root/'private/models-19.2.json';champ_path=root/'private/cdragon-champions-19.2.json'
m=json.loads(models_path.read_text());c=json.loads(champ_path.read_text());dd=json.loads((root/'catalog.json').read_text())
assert m['version']=='19.2' and c['set']==19
cc={x['id']:x for x in c['champions']}; ids={x['canonical_id'] for x in dd['rows']};assert set(cc)==ids and len(ids)==94
by_key=collections.defaultdict(list)
for item in m['models']:
    if item.get('champion') and item['kind'] in ('champion','character'):by_key[item['champion']].append(item)
alias_base={'DA_19_Ahri':'ahri19','DA_Seraphine19_Indie':'seraphineindie19'}
def short(item):
    return {k:item[k] for k in ('key','kind','file','bytes','vertices','triangles','bones','package') if k in item}|{'animation_roles':sorted({a.get('role') for a in item.get('animations',[]) if a.get('role')}),'animations':len(item.get('animations',[])),'has_problem':bool(item.get('problems') or item.get('error'))}
alt_body={'elise19_spider','elise19_heroaugment_override','nidalee19_cougar','shyvana19_dragon','seraphinerisingstar19','seraphinesuperstar19','sona19_heartsteel','sona19_ionicspark','sona19_kda','sona19_pentakill','sona19_truedamage','rakan19_uniquetraithistoryoverride','sona19_uniquetraithistoryoverride','rell19_3starhorse'}
rows=[]
for ident,item in sorted(cc.items()):
    candidates=by_key[item['key']]
    exact=[x for x in candidates if x['package'].split('/')[-1]==ident]
    if not exact and ident in alias_base: exact=[x for x in candidates if x['key']==alias_base[ident]]
    assert len(exact)==1,(ident, [x['key'] for x in candidates])
    base=exact[0]; assert 'file' in base
    variants=[]
    for variant in candidates:
        if variant['key']==base['key']:continue
        variant_type='body_form_candidate_requires_visual_review' if variant['key'] in alt_body or 'heroaugment' in variant['key'] else 'summon_prop_or_copy_not_shop_unit'
        variants.append(short(variant)|{'reference_category':variant_type})
    rows.append({'canonical_id':ident,'communitydragon_champion_key':item['key'],'name':item['name'],'shop_tier':item['cost'],'actual_price':item.get('price'),'copies':item.get('copies'),'unlock_required':bool(item.get('unlock')),'traits':item.get('traits',[]),'base_model':short(base),'alternate_references':variants})
out={'game_patch':'19.2','source_build_pin':m['pin'],'sources':{'models':{'url':'https://static.communitydragon.org/tft/19.2/cdragon/models/models.json','sha256':hashlib.sha256(models_path.read_bytes()).hexdigest()},'champions':{'url':'https://static.communitydragon.org/tft/19.2/cdragon/champions/en_us.json','sha256':hashlib.sha256(champ_path.read_bytes()).hexdigest()}},'model_counts_by_kind':dict(collections.Counter(x['kind'] for x in m['models'])),'canonical_ids':len(rows),'mapped_base_models':len(rows),'additional_associated_references':sum(len(x['alternate_references']) for x in rows),'source_total_base_model_bytes':sum(x['base_model']['bytes'] for x in rows),'sum_reference_bytes_is_not_download_count':True,'scope':'Metadata only. CommunityDragon volunteer extraction of Riot client assets; preserve copyright and policy scope. Mappings are factual source keys, no real-time assistant, no gameplay body recognition demonstrated. Alternate forms and props require separate labels; do not count every visual object as playable unit.','rows':rows}
(root/'3D-REFERENCE-CATALOG.json').write_text(json.dumps(out,indent=2,sort_keys=True)+'\n');print({k:v for k,v in out.items() if k!='rows'})
