"""Exact archived source relationship readiness, not live patch or recipe truth."""
from collections import Counter,defaultdict
from pathlib import Path
import argparse, hashlib,json,re,sys
ROOT=Path(__file__).resolve().parents[2]
C='tft-vnext-train/current-set19-identity/'
I='tft-intelligence/workstreams/items/'
PINS={
 C+'private/official-champions-16.24.1.json':'66c547d619290d5306d767fdf8c266873d1359fea9ec6c01c337aa313f29bf4f',
 C+'private/official-traits-16.24.1.json':'0f8886fd2209eb1219e67df793f7fcb8fa585b41e8d85433fe2ba6d3ccf3e439',
 C+'private/cdragon-champions-19.2.json':'aeede087ddc58e9fe2ebf6162a0cbd36fdc39d7416f6ae0e253c89d524dd006b',
 C+'TRAIT-CATALOG.json':'40450749da046bb7f8070e6e4bfb0281b4b23e018665540ded0cc76be72303e7',
 I+'items_manifest.json':'9c539091b8b5995c1737abe31a24e06ceca290ea58886e95459f002f4c7d31be',
 I+'riot_items.jsonl':'2063bbab6295af231cbdfb09392d4c41401a094e250bf7ddfef9060398046110',
 I+'community_item_definitions.jsonl':'e6a469f6a3aaba6ffb766e0d15e7ba8dc773a5478d9f355ed75c755fe86e1e90',
 I+'item_recipes.jsonl':'3255274f17a2b4331f8227b853a5e2f77834c04982f365197f8a5217976f19cb',
 I+'provider_id_candidates.jsonl':'492ba7d94df4b404463eb5e0d20e3a093c1b3b8822ccdc47dca5a5eadced4ca0',
 I+'mutator_index.jsonl':'8e1908b5cc446826de9e446ab01c7228cf1d035ed26814ca356959988f1889fa'}
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def pairs(items):
    x={}
    for k,v in items:need(k not in x,'duplicate JSON key');x[k]=v
    return x
def parse(b):return json.loads(b,object_pairs_hook=pairs,parse_constant=lambda _:(_ for _ in ()).throw(ValueError('nonfinite JSON')))
def typed(r,k,t):
    if k not in r:return 'missing',None
    v=r[k]
    if v is None:return 'null',None
    if type(v) is not t:return 'invalid_type',None
    if t is str and not v.strip():return 'invalid_value',None
    if t is list and (any(type(x) is not str or not x.strip() for x in v) or len(v)!=len(set(v))):return 'invalid_value',None
    return 'present',v
def index(rows,key):
    d={};bad=0;duplicates=set()
    for r in rows:
        s,v=typed(r,key,str)
        if s!='present':bad+=1;continue
        if v in d:duplicates.add(v)
        d[v]=r
    need(not duplicates and not bad,'incomplete/ambiguous identifier namespace')
    return d
def dd(raw,endpoint):
    need(raw.get('type')==endpoint and raw.get('version')=='16.24.1' and isinstance(raw.get('data'),dict),'wrong DD endpoint/version')
    return index(list(raw['data'].values()),'id')
def trait_key(i):return re.sub('19','',i.removeprefix('DA_')).casefold()
def trait_candidates(dd_traits,external):
    norm=defaultdict(list)
    for i in dd_traits:norm[trait_key(i)].append(i)
    s,keys=typed(external,'traits',list)
    if s!='present':return {'status':s,'candidate_ids':None,'dangling':0,'ambiguous':0,'direct_ids':0}
    matches=[];dangling=ambiguous=direct=0
    for k in keys:
        direct+=k in dd_traits
        ids=norm.get(k,[])
        if not ids:dangling+=1
        elif len(ids)>1:ambiguous+=1
        else:matches.append(ids[0])
    return {'status':'normalized_candidate_only' if not dangling and not ambiguous else 'unresolved_reference',
            'candidate_ids':matches if not dangling and not ambiguous else None,
            'dangling':dangling,'ambiguous':ambiguous,'direct_ids':direct}
def load(root=ROOT):
    raw={}
    for n,h in PINS.items():
        p=root/n;need(p.is_file() and not p.is_symlink(),'missing local source')
        b=p.read_bytes();need(sha(b)==h,'local input digest mismatch: '+n)
        raw[n]=[parse(l) for l in b.splitlines()] if n.endswith('.jsonl') else parse(b)
    m=raw[I+'items_manifest.json'];s={r['source_id']:r for r in m['sources']}
    need(s['dd:16.24.1']['locale']=='en_US' and s['dd:16.24.1']['version_path']==s['dd:16.24.1']['source_version_field']=='16.24.1','publisher item scope mismatch')
    need(s['cd:16.24']['locale']=='en_US' and s['cd:16.24']['version_path']=='16.24' and s['cd:16.24']['source_version_field'] is None,'community item scope mismatch')
    for name in ('riot_items.jsonl','community_item_definitions.jsonl','item_recipes.jsonl','provider_id_candidates.jsonl','mutator_index.jsonl'):
        rec=[x for x in m['tables'] if x['file']==name]
        need(len(rec)==1 and rec[0]['sha256']==PINS[I+name] and rec[0]['rows']==len(raw[I+name]),'item derived manifest mismatch')
    champs=dd(raw[C+'private/official-champions-16.24.1.json'],'tft-champion')
    traits=dd(raw[C+'private/official-traits-16.24.1.json'],'tft-trait')
    ext=raw[C+'private/cdragon-champions-19.2.json'];need(ext.get('set')==19,'wrong external champion set claim')
    external=index(ext['champions'],'id')
    tc=raw[C+'TRAIT-CATALOG.json'];need(tc['riot_data_dragon']=='16.24.1' and tc['official_trait_source_sha256']==PINS[C+'private/official-traits-16.24.1.json'] and tc['unit_trait_mapping_source']['sha256']==PINS[C+'private/cdragon-champions-19.2.json'],'derived trait source mismatch')
    dditems=index([r for r in raw[I+'riot_items.jsonl'] if r['source_id']=='dd:16.24.1'],'ref')
    cditems=index([r for r in raw[I+'community_item_definitions.jsonl'] if r['source_id']=='cd:16.24'],'ref')
    index(list(dditems.values()),'provider_item_id');index(list(cditems.values()),'provider_item_id')
    edges=[r for r in raw[I+'provider_id_candidates.jsonl'] if r['left_ref'] in dditems]
    recipes=[r for r in raw[I+'item_recipes.jsonl'] if r['source_id']=='cd:16.24']
    mutators=[r for r in raw[I+'mutator_index.jsonl'] if r['source_id']=='cd:16.24']
    return champs,traits,external,tc,dditems,cditems,edges,recipes,mutators
def audit(data):
    c,t,e,tc,di,ci,edges,recipes,mut=data
    nested=defaultdict(set);st=Counter();cdiff=defaultdict(Counter);direct=edges_total=dangling_tr=ambiguous_tr=0
    for i in set(c)&set(e):
        for a,b,typ in [('name','name',str),('cost','cost',int),('tier','cost',int),('cost','price',int)]:
            sa,va=typed(c[i],a,typ);sb,vb=typed(e[i],b,typ)
            cdiff[a+'__'+b][('equal' if va==vb else 'different') if sa==sb=='present' else 'unknown_'+sa+'__'+sb]+=1
        z=trait_candidates(t,e[i]);st[z['status']]+=1
        direct+=z['direct_ids'];dangling_tr+=z['dangling'];ambiguous_tr+=z['ambiguous'];s,k=typed(e[i],'traits',list)
        if s=='present':edges_total+=len(k)
        if z['candidate_ids'] is not None:
            for tid in z['candidate_ids']:nested[tid].add(i)
    derived=index(tc['rows'],'official_trait_id')
    mismatch=sum(set(r['canonically_associated_ids'])!=nested.get(i,set()) for i,r in derived.items())
    dangling_candidate=sum(r['right_ref'] not in ci or di[r['left_ref']]['provider_item_id']!=ci[r['right_ref']]['provider_item_id'] for r in edges)
    dup_l=sum(n>1 for n in Counter(r['left_ref'] for r in edges).values())
    dup_r=sum(n>1 for n in Counter(r['right_ref'] for r in edges).values())
    recipe_missing=sum(ref not in ci for r in recipes for ref in r['input_refs']+[r['output_ref']])
    set19=sum(r.get('set_number')==19 or r.get('mutator')=='TFTSet19' or r.get('set_label')=='19' for r in mut)
    # Publisher fields are inspected for explicit relationships; absent does not mean no traits/components.
    return {'scope':'archived static source relationships only; no live build, mechanics or rights claim',
      'publisher':{'champions':len(c),'traits':len(t),'items_derived':len(di),
        'champion_rows_with_direct_trait_fields':sum(any(k in r for k in ('traits','trait_ids','traitIds')) for r in c.values()),
        'trait_rows_with_direct_champion_fields':sum(any(k in r for k in ('champions','units','champion_ids')) for r in t.values()),
        'item_rows_with_direct_recipe_fields_in_derived_table':sum(any(k in r for k in ('components','ingredients','recipe','input_refs','builds_into')) for r in di.values()),
        'raw_publisher_item_relationship_coverage':'unknown_raw_source_not_retained_in_this_audit'},
      'external_champion':{'rows':len(e),'exact_shared_ids':len(set(c)&set(e)),'publisher_only':len(set(c)-set(e)),'external_only':len(set(e)-set(c)),
        'compared_typed_fields':{k:dict(v) for k,v in cdiff.items()},'candidate_trait_status_by_champion':dict(st),
        'source_trait_edge_occurrences':edges_total,'literal_publisher_trait_id_edges':direct,
        'dangling_normalized_trait_edge_occurrences':dangling_tr,'ambiguous_normalized_trait_edge_occurrences':ambiguous_tr,
        'normalized_candidate_trait_ids_used':len(nested),'derived_trait_catalog_id_coverage':len(set(derived)&set(t)),
        'derived_candidate_association_mismatches':mismatch,'normalized_trait_key_collision_groups':sum(n>1 for n in Counter(trait_key(i) for i in t).values()),
        'candidate_only':True},
      'external_item':{'rows':len(ci),'exact_string_candidate_edges':len(edges),'candidate_edge_invalid_or_dangling':dangling_candidate,
        'candidate_left_ambiguity_groups':dup_l,'candidate_right_ambiguity_groups':dup_r,
        'candidate_names_agree_in_derived_record':sum(r.get('name_agrees') is True for r in edges),
        'candidate_typed_name_comparisons':dict(Counter(('equal' if typed(di[r['left_ref']],'display_name',str)[1]==typed(ci[r['right_ref']],'display_name',str)[1] else 'different') if typed(di[r['left_ref']],'display_name',str)[0]==typed(ci[r['right_ref']],'display_name',str)[0]=='present' else 'unknown' for r in edges if r['right_ref'] in ci)),
        'recipe_rows':len(recipes),'dangling_recipe_ref_occurrences':recipe_missing,
        'recipe_output_refs_with_candidate_link':len({r['output_ref'] for r in recipes}&{r['right_ref'] for r in edges}),
        'external_mutator_count':len(mut),'set19_listing_count':set19,'live_recipe_bridge_available':False},
        'exact_live_patch_verified':False,'training_or_redistribution_rights_verified':False}
def query(data,scope,version,locale,kind,provider_id):
    c,t,e,tc,di,ci,edges,recipes,mut=data
    base={'status':'unknown','provider_scope':scope,'version':version,'kind':kind,'relationships':None,'verified_live':False}
    if scope!='DataDragon' or version!='16.24.1' or locale!='en_US':return base|{'reason':'exact_snapshot_unavailable'}
    need(type(provider_id) is str and provider_id.strip(),'exact provider ID required')
    if kind=='champion':
        if provider_id not in c:return base|{'reason':'exact_id_unavailable'}
        if provider_id not in e:return base|{'reason':'publisher_trait_field_absent_external_id_missing'}
        z=trait_candidates(t,e[provider_id])
        return base|{'reason':'publisher_trait_field_absent','external_candidate':z|{'scope':'CommunityDragon archived tft/19.2 normalized keys; no exact publisher relation'}}
    if kind=='item':
        refs=[ref for ref,r in di.items() if r.get('provider_item_id')==provider_id]
        if len(refs)!=1:return base|{'reason':'exact_id_unavailable_or_ambiguous'}
        ee=[r for r in edges if r['left_ref']==refs[0]]
        valid=[r['right_ref'] for r in ee if r['right_ref'] in ci and ci[r['right_ref']]['provider_item_id']==provider_id]
        matches=[r for r in recipes if r['output_ref'] in valid and all(x in ci for x in r['input_refs'])]
        return base|{'reason':'publisher_recipe_fields_absent_in_derived_table','external_candidate':{'exact_id_candidate_count':len(valid),'archived_recipe_output_record_count':len(matches),'scope':'CommunityDragon 16.24 external namespace; no listed Set19 bridge; no component IDs exposed'}}
    return base|{'reason':'unsupported_relationship_kind'}
if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--query',action='store_true');a=ap.parse_args();d=load()
    print(json.dumps(query(d,**parse(sys.stdin.read())) if a.query else audit(d),indent=2))
