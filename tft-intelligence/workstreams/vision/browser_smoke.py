"""Optional offline Playwright smoke (no network, uses locally installed Chromium)."""
import argparse,json
from pathlib import Path
from playwright.sync_api import sync_playwright
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--chromium',required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
 base=Path(__file__).resolve().parent;requests=[]
 with sync_playwright() as p:
    b=p.chromium.launch(executable_path=a.chromium,headless=True,args=['--no-sandbox','--disable-dev-shm-usage','--disable-gpu','--no-zygote','--single-process'])
    c=b.new_context(accept_downloads=True,offline=True);page=c.new_page()
    page.on('request',lambda req:requests.append(req.url.split(':',1)[0]))
    page.goto((base/'checks/fixture-review.html').as_uri());page.wait_for_function("document.querySelector('canvas').width === 640",timeout=5000)
    for field,v in [('field','fixture.counter_text'),('reviewer','test-r1'),('val','42'),('coords','64,74,192,138')]:page.fill('#'+field,v)
    page.click('#add');assert '1 annotation' in page.inner_text('#feedback')
    with page.expect_download(timeout=5000) as dl:page.click('#save')
    ann=json.loads(Path(dl.value.path()).read_text());assert ann['value']==42 and ann['pts']==0 and ann['bbox_xyxy_px']==[64,74,192,138] and ann['review_status']=='single_unadjudicated'
    page.click('#next');assert '2 / 7' in page.inner_text('#where')
    assert not set(requests)&{'http','https','ws','wss'}
    b.close();a.out.write_text(json.dumps(dict(offline_browser=True,external_requests=0,frames=7,download='jsonl',exported_annotation=ann),indent=2)+'\n')
 print('Review end to end: PASS')
if __name__=='__main__':main()
