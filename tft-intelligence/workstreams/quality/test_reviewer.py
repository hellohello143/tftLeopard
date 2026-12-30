"""Optional headless UI smoke: requires Playwright, chromium, and ffmpeg."""
import os, json, shutil, subprocess, tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright
HERE=Path(__file__).resolve().parent
with tempfile.TemporaryDirectory(dir=HERE) as d:
    d=Path(d);vid=d/'generated.webm'
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=c=navy:s=320x180:r=12:d=2','-c:v','libvpx','-b:v','40k','-an',str(vid)],check=True)
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path=os.getenv('CHROMIUM_BIN') or shutil.which('chromium'),args=['--disable-dev-shm-usage','--no-sandbox'])
        page=b.new_page(viewport={'width':1120,'height':800});errors=[];remote=[]
        page.on('pageerror',lambda e:errors.append(str(e)));page.on('request',lambda r:remote.append(r.url) if r.url.startswith(('http:','https:')) else None)
        page.goto((HERE/'reviewer.html').as_uri());page.locator('#file').set_input_files(str(vid));page.wait_for_function('document.querySelector("video").readyState>=2')
        for key,val in [('source','syn:test-video'),('match','syn:match-a'),('subject','syn:unit-1'),('field','item.equipped'),('note','Synthetic UI check; not gameplay.')]:
            page.locator('#'+key).fill(val)
        page.locator('#next').click();page.wait_for_function('!document.querySelector("video").seeking && document.querySelector("video").currentTime>0.2')
        c=page.locator('canvas').bounding_box();x,y,w,h=[c[k] for k in ['x','y','width','height']]
        page.mouse.move(x+w*.15,y+h*.2);page.mouse.down();page.mouse.move(x+w*.65,y+h*.75,steps=5);page.mouse.up()
        page.locator('#value').fill('syn:item-a');page.locator('button[type=submit]').click()
        assert page.locator('#rows li').count()==1
        page.locator('#visibility').select_option('ambiguous');page.locator('button[type=submit]').click();assert page.locator('#rows li').count()==1
        page.locator('#value').fill('');page.locator('#candidates').fill('syn:item-a, syn:item-b');page.locator('button[type=submit]').click()
        assert page.locator('#rows li').count()==2
        with page.expect_download() as dl:page.locator('#export').click()
        out=d/'out.jsonl';dl.value.save_as(str(out));rows=[json.loads(s) for s in out.read_text().splitlines()]
        assert rows[0]['media_time_ms']==250 and rows[0]['value']=='syn:item-a' and rows[1]['value'] is None and len(rows[1]['candidates'])==2
        assert all(abs(a-z)<.015 for a,z in zip(rows[0]['box_xyxy_normalized'],[.15,.2,.65,.75]))
        page.locator('#undo').click();assert page.locator('#rows li').count()==1
        page.set_viewport_size({'width':390,'height':844});assert page.evaluate('document.documentElement.scrollWidth<=window.innerWidth')
        assert not errors and not remote,(errors,remote);b.close()
        print('PASS: local file, seek, normalized box, hidden rejection, candidate set, 2-row JSONL, undo, 390px layout, zero network requests; synthetic video only.')
