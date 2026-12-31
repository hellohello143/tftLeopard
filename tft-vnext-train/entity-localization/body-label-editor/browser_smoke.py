"""Optional actual local Chromium browser smoke on generated fixtures. No installation/network."""
import json
import math
import os
import sys
import tempfile
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright, expect
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/'body-training-contract-v2'))
from intake import draft

def main():
    specified=os.environ.get('CHROMIUM_PATH')
    cache=Path(os.environ.get('PLAYWRIGHT_BROWSERS_PATH',str(Path.home()/'.cache/ms-playwright')))
    paths=[Path(specified)] if specified else [*cache.glob('chromium-*/chrome-linux64/chrome'),*cache.glob('chromium-*/chrome-linux/chrome'),Path('/usr/lib/chromium/chromium'),Path('/opt/codex/browsers/chromium/chrome')]
    executable=next((str(p) for p in paths if p.is_file()),None)
    if executable is None:
        print('Browser smoke NOT RUN: no Chromium executable at selected path. Set CHROMIUM_PATH to an installed executable.')
        return 2
    with tempfile.TemporaryDirectory() as tmp:
        base=Path(tmp);one=base/'one.png';two=base/'two.png'
        Image.new('RGB',(160,96),(40,70,90)).save(one)
        Image.new('RGB',(160,96),(12,25,30)).save(two)
        doc=draft(base,[one.name,two.name],creator='generated',recording='smoke',match='smoke',duplicate_family='generated',partition='train')
        manifest=base/'intake.json';manifest.write_text(json.dumps(doc))
        with sync_playwright() as pw:
            b=pw.chromium.launch(executable_path=executable,headless=True,args=['--no-sandbox','--disable-background-networking','--disable-component-update','--disable-default-apps','--disable-sync'])
            page=b.new_page(viewport={'width':1180,'height':830},accept_downloads=True)
            errors=[];external=[];page.on('pageerror',lambda e:errors.append(str(e)))
            page.on('request',lambda req:external.append(req.url) if req.url.startswith(('http:','https:')) else None)
            try:
                page.goto((ROOT/'index.html').as_uri())
                page.locator('#intake').set_input_files(manifest)
                def open_image(path,index):
                    page.locator('#source').set_input_files(path);page.locator('#open').click()
                    expect(page.locator('#sourceInfo')).to_contain_text(doc['sources'][index]['sha256'])
                    expect(page.locator('#raster')).to_be_visible()
                open_image(one,0);page.locator('#scene').select_option('gameplay')
                canvas=page.locator('#raster')
                # Actual CSS-scaled pointer drag, using integer client positions.
                rect=canvas.bounding_box();x0=math.ceil(rect['x']+rect['width']*.20);y0=math.ceil(rect['y']+rect['height']*.20)
                x1=math.floor(rect['x']+rect['width']*.50);y1=math.floor(rect['y']+rect['height']*.65)
                page.mouse.move(x0,y0);page.mouse.down();page.mouse.move(x1,y1);page.mouse.up()
                predicted=[math.floor((x0-rect['x'])*160/rect['width']),math.floor((y0-rect['y'])*96/rect['height']),
                           math.ceil((x1-rect['x'])*160/rect['width']),math.ceil((y1-rect['y'])*96/rect['height'])]
                actual=[int(page.locator('#'+k).input_value()) for k in ['left','top','right','bottom']]
                assert all(abs(x-y)<=1 for x,y in zip(actual,predicted)),(actual,predicted)
                # Keyboard/native-coordinate fields give exact integer precision.
                target=[34,21,81,63]
                for field,value in zip(['left','top','right','bottom'],target):page.locator('#'+field).fill(str(value))
                page.locator('#commit').click();expect(page.locator('#saved option')).to_have_count(2)
                page.locator('#saved').select_option('bodies:0');page.locator('#right').fill('82');page.locator('#commit').click()
                expect(page.locator('#saved option').nth(1)).to_contain_text('34,21,82,63')
                page.locator('#delete').click();expect(page.locator('#saved option')).to_have_count(1)
                page.locator('#undo').click();expect(page.locator('#saved option')).to_have_count(2)
                page.locator('#zoom').select_option('2');assert canvas.bounding_box()['width']>rect['width']
                page.locator('#zoom').select_option('1');page.set_viewport_size({'width':420,'height':820});assert canvas.bounding_box()['width']<rect['width']
                page.locator('#exhaustive').check()
                with page.expect_download() as d:page.locator('#export').click()
                saved=base/'actor-geometry.json';d.value.save_as(saved)
                out=json.loads(saved.read_text());assert out['bodies'][0]['bbox_xyxy_px']==[34,21,82,63]
                assert out['coverage']=='exhaustive_visible' and not out['verified_empty_actor_region']
                open_image(two,1);page.locator('#scene').select_option('other')
                page.locator('#exhaustive').check();page.locator('#empty').check()
                with page.expect_download() as d:page.locator('#export').click()
                saved=base/'empty-geometry.json';d.value.save_as(saved);out=json.loads(saved.read_text())
                assert out['verified_empty_actor_region'] and not out['bodies']
                assert not errors,errors
                assert not external,external
            finally:b.close()
    print('Browser generated fixture smoke passed: source hash, pointer/keyboard boxes, update/delete/undo, responsive zoom, two geometry-only downloads, no external requests.')
    return 0
if __name__=='__main__':sys.exit(main())
