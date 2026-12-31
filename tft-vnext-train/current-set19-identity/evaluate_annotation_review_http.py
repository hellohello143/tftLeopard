"""Generated-only loopback HTTP and JavaScript syntax smoke test."""
import io,json,re,subprocess,sys,tempfile,urllib.request,urllib.error
from pathlib import Path
from PIL import Image
from annotation_review import read_review,sha
from test_annotation_review import Fixture

def main():
 root=Path(__file__).resolve().parent
 with tempfile.TemporaryDirectory()as temp:
  base=Path(temp);f=Fixture(base);session=f.session();out=base/'saved.json';p=subprocess.Popen([sys.executable,str(root/'annotation_review.py'),'--base',temp,'--manifest',str(base/'manifest.json'),'serve','--source','source','--reviewer','http-fixture','--output',str(out),'--port','0'],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
  try:
   line=p.stdout.readline();address=line.split()[1].rstrip('.');assert address.startswith('http://127.0.0.1:')
   def get(path):
    with urllib.request.urlopen(address+path,timeout=4)as x:return x.status,x.headers,x.read()
   def post(payload,token=None,origin=None):
    h={'Content-Type':'application/json'}
    if token:h['X-Review-Token']=token
    if origin:h['Origin']=origin
    r=urllib.request.Request(address+'api/save',json.dumps(payload).encode(),h,method='POST')
    try:
     with urllib.request.urlopen(r,timeout=4)as x:return x.status,json.loads(x.read())
    except urllib.error.HTTPError as e:return e.code,json.loads(e.read())
   code,headers,html=get('');assert code==200 and headers['Cross-Origin-Resource-Policy']=='same-origin' and headers['Cache-Control']=='no-store';script=html.decode().split('<script>')[1].split('</script>')[0];subprocess.run(['node','--check','-'],input=script,text=True,check=True);token=re.search("const token='([^']+)'",script).group(1)
   code,_,raw=get('api/source');meta=json.loads(raw);assert meta['source']['sha256']==f.rows[0]['sha256'] and meta['reviewer_key']=='http-fixture'
   code,_,png=get('raster.png');assert sha(Image.open(io.BytesIO(png)).convert('RGB').tobytes())==meta['source']['raster_rgb_sha256']
   assert post(f.draft())[0]==403;assert post(f.draft(),token,'https://example.invalid')[0]==403
   bad=f.draft();bad['panel']['name']['literal']=3;assert post(bad,token,address.rstrip('/'))[0]==400
   status,reply=post(f.draft(),token,address.rstrip('/'));assert status==200 and reply['saved'];record,h=read_review(session,out);assert record['relation']['status']=='direct_visible_selection'and record['canonical_identity']is None and h==reply['review_sha256']
   assert post(f.draft(),token,address.rstrip('/'))[0]==409
  finally:
   p.terminate()
   try:p.wait(timeout=3)
   except subprocess.TimeoutExpired:p.kill();p.wait()
 print(json.dumps({'generated_fixture_http_smoke':'passed','javascript_syntax_check':'passed','source_pixel_display_sha_verified':True,'invalid_origin_or_missing_token_rejected':True,'invalid_review_rejected':True,'valid_local_review_saved_and_revalidated':True,'duplicate_review_overwrite_rejected':True,'actual_browser_visual_interaction_test':'not_executed_missing_local_chromium_binary','actual_gameplay_sources':0,'canonical_identity_assignments':0,'scope':'Generated raster and localhost HTTP service only. Static UI JS syntax verified, native browser interaction test optional and not completed on machine. No external network, no model or annotation accuracy use.'},indent=2))
if __name__=='__main__':main()
