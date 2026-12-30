"""Bounded static-still review importer (no collector dataset embedded).
Input is operator-curated JSON, after confirming each URL and scope:
 { "url": "...", "source_page": "...", "rights_scope": "private_diagnostic",
   "source_group": "...", "publication_date_context": "...",
   "capture_date": null, "patch_claim": null }
Never fetch video, audio, playlists, gated resources or streams.
"""
from argparse import ArgumentParser
from pathlib import Path
from urllib.parse import urlparse
import json,urllib.request,io,hashlib,re
from PIL import Image
MAX=8*1024*1024
ALLOWED={'i.ytimg.com','cmsassets.rgpub.io','i.redd.it','preview.redd.it','raw.githubusercontent.com'}
def validate(r):
 req={'url','source_page','rights_scope','source_group','publication_date_context'}
 if req-set(r):raise ValueError('required metadata absent')
 if r['rights_scope']!='private_diagnostic':raise ValueError('private-diagnostic scope explicitly required')
 p=urlparse(r['url'])
 if p.scheme!='https' or p.netloc not in ALLOWED or p.username or p.password:raise ValueError('static image host not allowed')
 if p.netloc=='i.ytimg.com':
  if not re.fullmatch(r'/vi/[A-Za-z0-9_-]{11}/(?:hq[123]|maxres[123]|maxresdefault)\.jpg',p.path):raise ValueError('ordinary static thumbnails only')
 elif not p.path.lower().endswith(('.jpg','.jpeg','.png','.webp')):raise ValueError('strict still extension required')
 if p.fragment:raise ValueError('invalid fragment')
 return r
class NoRedirect(urllib.request.HTTPRedirectHandler):
 def redirect_request(self,*a,**k):return None
def fetch(r,out):
 validate(r);a=dict(r)
 try:
  with urllib.request.build_opener(NoRedirect()).open(r['url'],timeout=15) as resp:
   validate(dict(r,url=resp.geturl()))
   typ=resp.headers.get('Content-Type','')
   if not typ.startswith('image/'):raise ValueError('not image response')
   b=resp.read(MAX+1)
  if len(b)>MAX:raise ValueError('still exceeds cap')
  with Image.open(io.BytesIO(b)) as im:
   if getattr(im,'n_frames',1)!=1 or im.format not in ('JPEG','PNG','WEBP'):raise ValueError('no animated media')
   w,h=im.size
   if w*h>24_000_000:raise ValueError('oversized pixel count')
   ext={'JPEG':'jpg','PNG':'png','WEBP':'webp'}[im.format];im.verify()
  sha=hashlib.sha256(b).hexdigest();name=sha+'.'+ext
  (out/name).write_bytes(b)
  a.update(verified=True,sha256=sha,local_name=name,dimensions=[w,h],bytes=len(b),manual_review='unreviewed',unit_identity_ground_truth=None,training_allowed=False)
 except (ValueError,OSError) as e:a.update(verified=False,error=str(e))
 return a
def main():
 p=ArgumentParser();p.add_argument('--review-approved-manifest',required=True,type=Path);p.add_argument('--private-output',required=True,type=Path);a=p.parse_args()
 data=json.loads(a.review_approved_manifest.read_text())
 if not isinstance(data,list) or len(data)>100:raise ValueError('one bounded review batch only, <=100 explicitly approved static still records')
 for r in data:validate(r)
 out=a.private_output;out.mkdir(parents=True,exist_ok=True)
 rows=[fetch(r,out) for r in data]
 (out/'PRIVATE-manifest.json').write_text(json.dumps(rows,indent=2)+'\n')
 print(json.dumps({'attempted':len(rows),'verified':sum(r.get('verified',False) for r in rows),'exact_hash_unique':len({r['sha256'] for r in rows if r.get('verified')}),'training_ready':0,'locked_benchmark_count':0}))
if __name__=='__main__':main()
