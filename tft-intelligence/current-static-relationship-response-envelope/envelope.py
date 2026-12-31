"""Opt-in, local request-coordinate response envelope; no new inference."""
from pathlib import Path
import argparse,hashlib,json,sys,types
BASE=Path(__file__).resolve().parent
LEGACY=BASE.parent/'current-static-relationships/relationships.py'
LEGACY_SHA256='873c1dcc2b2f6cd4a47c8d3a6274d4d8c38f95cc9105bf84d9059f4271693232'
KEYS=('scope','version','locale','kind','provider_id')
def need(ok,msg):
 if not ok:raise ValueError(msg)
def validate(q):
 need(type(q) is dict and set(q)==set(KEYS),'exact request fields required')
 for k in KEYS:
  v=q[k]
  need(type(v) is str and 0<len(v)<=(256 if k=='provider_id' else 100) and bool(v.strip()) and all(ord(c)>=32 and ord(c)!=127 and not 0xD800<=ord(c)<=0xDFFF for c in v),'invalid bounded coordinate '+k)
 return {k:q[k] for k in KEYS}
def parse(raw):
 need(type(raw) is bytes and 0<len(raw)<=8192,'bounded UTF-8 request required')
 def pairs(items):
  d={}
  for k,v in items:
   need(k not in d,'duplicate JSON key');d[k]=v
  return d
 def bad(_):raise ValueError('nonfinite JSON')
 return validate(json.loads(raw.decode('utf-8'),object_pairs_hook=pairs,parse_constant=bad))
def legacy():
 need(LEGACY.is_file() and not LEGACY.is_symlink(),'legacy source missing')
 b=LEGACY.read_bytes()
 need(hashlib.sha256(b).hexdigest()==LEGACY_SHA256,'legacy source pin mismatch')
 m=types.ModuleType('pinned_legacy_relationships')
 m.__file__=str(LEGACY)
 exec(compile(b,m.__file__,'exec'),m.__dict__)
 return m
def envelope(data,request,*,legacy_query=None):
 q=validate(request)
 if legacy_query is None:legacy_query=legacy().query
 result=legacy_query(data,**q)
 return {'schema_version':1,'scope':'opt_in_static_relationship_response_envelope',
         'requested_coordinates':{'provider_scope':q['scope'],'version':q['version'],'locale':q['locale'],'kind':q['kind'],'provider_id':q['provider_id']},
         'coordinates_are_request_not_verified_source_truth':True,
         'result':result}
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--private-local',action='store_true')
 a=p.parse_args()
 if not a.private_local:p.error('approved private local archive and explicit --private-local required')
 try:
  q=parse(sys.stdin.buffer.read(8193));m=legacy();data=m.load()
  print(json.dumps(envelope(data,q,legacy_query=m.query),ensure_ascii=False,indent=2,allow_nan=False))
 except (ValueError,TypeError,KeyError,OSError,UnicodeError) as e:p.error(str(e))
if __name__=='__main__':main()
