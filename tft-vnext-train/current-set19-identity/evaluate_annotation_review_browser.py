"""Optional generated fixture local browser end-to-end smoke test.
Requires Playwright and local Chromium; no service login or internet access.
"""
import json,os,subprocess,sys,tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright
from test_annotation_review import Fixture
from annotation_review import read_review

def main():
 root=Path(__file__).resolve().parent
 with tempfile.TemporaryDirectory()as temp:
  base=Path(temp);f=Fixture(base);session=f.session();out=base/'saved.json';p=subprocess.Popen([sys.executable,str(root/'annotation_review.py'),'--base',temp,'--manifest',str(base/'manifest.json'),'serve','--source','source','--reviewer','browser-fixture','--output',str(out),'--port','0'],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
  try:
   line=p.stdout.readline();address=line.split()[1].rstrip('.')
   assert address.startswith('http://127.0.0.1:')
   with sync_playwright()as pw:
    browser=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH','/usr/bin/chromium'),headless=True,args=['--no-sandbox','--disable-background-networking','--disable-component-update','--disable-default-apps','--disable-sync'])
    try:
     page=browser.new_page(viewport={'width':1200,'height':900});errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
     page.goto(address);page.wait_for_function("document.getElementById('canvas').width===100 && document.getElementById('meta').textContent.includes('browser-fixture')")
     canvas=page.locator('#canvas');b=canvas.bounding_box();assert b is not None
     def focuskey(k):canvas.focus();page.keyboard.press(k)
     def drag(x1,y1,x2,y2):
      px=lambda x:b['x']+x*b['width']/100;py=lambda y:b['y']+y*b['height']/80
      page.mouse.move(px(x1),py(y1));page.mouse.down();page.mouse.move(px(x2),py(y2));page.mouse.up();focuskey('Enter')
     focuskey('p');drag(70,5,98,54);focuskey('n');drag(72,12,96,18);page.locator('#literal').fill('Example');focuskey('b');drag(10,32,28,59);focuskey('ArrowRight');focuskey('ArrowLeft');focuskey('Shift+ArrowRight');focuskey('Enter')
     page.locator('#relStatus').select_option('direct_visible_selection');page.locator('#relBody').select_option('body-1');page.locator('#unresolved').uncheck();focuskey('r');drag(10,55,29,62)
     rejected=page.request.post(address+'api/save',data={});assert rejected.status==403
     page.locator('#save').click();page.wait_for_function("document.getElementById('status').textContent.includes('Saved independent local review')")
     assert not errors,errors;record,_=read_review(session,out);assert record['panel']['name']['literal']=='Example';assert record['relation']['status']=='direct_visible_selection' and record['canonical_identity']is None;assert record['bodies'][0]['bbox_xyxy_px']==[10,32,30,60]
     assert page.locator('#save').is_disabled()
    finally:browser.close()
  finally:
   p.terminate()
   try:p.wait(timeout=3)
   except subprocess.TimeoutExpired:p.kill();p.wait()
 print(json.dumps({'generated_fixture_browser_smoke':'passed','keyboard_mode_selection':True,'pointer_native_bbox':True,'keyboard_move_resize_commit':True,'local_save_roundtrip_hash_revalidated':True,'untrusted_post_rejected':True,'canonical_identity_assignments':0,'actual_gameplay_sources':0,'scope':'Local Chromium on a generated fixture, browser UI and source-bound private save only. No actual annotation accuracy or user data.'},indent=2))
if __name__=='__main__':main()
