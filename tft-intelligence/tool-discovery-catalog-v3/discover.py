"""Opt-in metadata discovery. Never imports indexed tools, reads private input data or runs argv."""
from pathlib import Path,PurePosixPath
import argparse,hashlib,json,re
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent.parent
EXTENSION_SHA='201ad691be8ee0cf0d158fd4274448de03487b32f9d1d073a5e3217b6ec40199'
MAX=250_000
IDS=('static-semantic-query','trait-locale-parity','static-version-diff','current-static-relationships','recipe-index-opt-in')
ROUTE_KEYS={'scope','provider','version','locale','kind','operation'}
BASE_PATHS={'tft-intelligence/tool-discovery-v2/extension.json','tft-intelligence/tool-discovery-v2/discover_v2.py','tft-intelligence/AGENT_GUIDE.md'}
def need(ok,msg):
    if not ok:raise ValueError(msg)
def pairs(items):
    d={}
    for k,v in items:need(k not in d,'duplicate JSON key');d[k]=v
    return d
def parse(s):return json.loads(s,object_pairs_hook=pairs,parse_constant=lambda _:(_ for _ in ()).throw(ValueError('nonfinite JSON')))
def allowed_path(path):
    if not isinstance(path,str) or not path.startswith('tft-intelligence/'):return False
    parts=PurePosixPath(path).parts
    return len(parts)==3 and parts[1] in set(IDS)|{'recipe-graph-audit','tool-discovery-v2'} and bool(re.fullmatch(r'[A-Za-z0-9_.-]+',parts[2])) and parts[2] not in ('.','..') and not parts[2].startswith('.') or path in BASE_PATHS
def read_file(root,path):
    need(allowed_path(path),'source path not in curated scope')
    b=Path(root)
    p=b/path
    need(not any((b.joinpath(*PurePosixPath(path).parts[:i])).is_symlink() for i in range(1,len(PurePosixPath(path).parts)+1)),'symlink source path')
    need(p.is_file() and 0<p.stat().st_size<=MAX,'missing or oversize source file')
    return p.read_bytes()
def verify(root,pin):
    try:
        need(type(pin) is dict and set(pin)=={'path','bytes','sha256'} and type(pin['bytes']) is int and 0<pin['bytes']<=MAX and bool(re.fullmatch('[0-9a-f]{64}',pin['sha256'])),'invalid pin')
        b=read_file(root,pin['path']);need(len(b)==pin['bytes'] and hashlib.sha256(b).hexdigest()==pin['sha256'],'source hash mismatch')
        return b
    except (ValueError,OSError,TypeError,KeyError):return None
def route_valid(x):
    return type(x) is dict and set(x)==ROUTE_KEYS and all(type(v) is str and 0<len(v)<=100 for v in x.values())
def load(root=ROOT,extension_path=HERE/'extension.json'):
    p=Path(extension_path);need(p.is_file() and not p.is_symlink() and 0<p.stat().st_size<=MAX,'invalid extension file')
    b=p.read_bytes();need(hashlib.sha256(b).hexdigest()==EXTENSION_SHA,'extension pin mismatch')
    d=parse(b);need(d['schema_version']==3 and d['extension_kind']=='opt_in_catalog_query_discovery','invalid extension schema')
    need({p['path'] for p in d['base_source_pins']}==BASE_PATHS and all(verify(root,p) is not None for p in d['base_source_pins']),'base v2/guide pin mismatch')
    need(tuple(t['id'] for t in d['tools'])==IDS,'unexpected tool list')
    for t in d['tools']:
        need(all(route_valid(x) for x in t['coordinates']) and t['example_route'] in t['coordinates'],'invalid route schema')
        need(t['descriptive_argv'][:2]==['python','-B'] and t['descriptive_argv'][2]==t['runtime_entrypoint'] and allowed_path(t['runtime_entrypoint']),'unexpected entrypoint')
    return d
def check_tool(root,tool):
    checked=set()
    all_good=True
    for p in tool['manifest_pins']:
        b=verify(root,p)
        if b is None:all_good=False;continue
        checked.add(p['path']);m=parse(b)
        parent=str(PurePosixPath(p['path']).parent)
        for row in m['files']:
            path=parent+'/'+row['path']
            q=dict(path=path,sha256=row['sha256'],bytes=row['bytes'])
            if verify(root,q) is None:all_good=False
            else:checked.add(path)
        for path,h in m.get('existing_workspace_dependencies',{}).items():
            try:
                v=read_file(root,path)
                if hashlib.sha256(v).hexdigest()!=h:all_good=False
                else:checked.add(path)
            except (ValueError,OSError,TypeError):all_good=False
    return dict(status='source_pins_match' if all_good else 'source_missing_or_changed',verified_source_file_count=len(checked))
def tailored_stdin(t,route):
    q=t['stdin_example']
    if q is None:return None
    q=dict(q)
    if t['id']=='static-semantic-query':
        q.update(version=route['version'],kind=route['kind'],locale=route['locale'])
        if q['kind']!='champion':q['filters']={}
    elif t['id']=='trait-locale-parity':q['locale']=route['locale']
    elif t['id']=='current-static-relationships':
        q['kind']=route['kind'];q['provider_id']='{exact_archived_'+route['kind']+'_id}'
    return q
def discover(doc,root=ROOT,tool_id=None,route=None,verify_sources=False):
    if tool_id is not None:need(tool_id in IDS,'unknown tool id')
    if route is not None:need(route_valid(route),'invalid typed route')
    results=[]
    for t in doc['tools']:
        if tool_id is not None and tool_id!=t['id']:continue
        exact=route in t['coordinates'] if route is not None else None
        if route is not None and not exact:continue
        r={k:t[k] for k in ('id','source','coordinates','example_route','authorized_runtime_inputs','interface','result_scope','limitations','unknown_behavior')}
        r['route_match']=exact
        c=check_tool(root,t) if verify_sources else {'status':'not_verified','verified_source_file_count':0}
        r['source_check']=c
        # Verified package does not validate private runtime inputs or confer authorization.
        r['descriptive_command']=None
        if exact and c['status']=='source_pins_match':
            r['descriptive_command']={'argv':t['descriptive_argv'],'stdin_example':tailored_stdin(t,route),'example_requires_private_inputs':True,'automatically_executed':False}
        results.append(r)
    return {'schema_version':3,'scope':'opt_in_static_catalog_discovery_only',
            'route_status':'metadata_only' if route is None else 'exact_route_advertised' if results else 'unsupported_exact_route',
            'base_source_pins_verified':True,'runtime_inputs_verified':False,
            'runtime_authorized_by_discovery':False,'verified_live_patch':False,'tools':results}
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--tool',choices=IDS);p.add_argument('--verify',action='store_true');p.add_argument('--route-json')
    a=p.parse_args()
    try:
        route=parse(a.route_json) if a.route_json else None
        print(json.dumps(discover(load(),tool_id=a.tool,route=route,verify_sources=a.verify),indent=2))
    except (ValueError,KeyError,OSError,TypeError) as e:p.error(str(e))
