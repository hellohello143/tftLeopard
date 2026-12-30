#!/usr/bin/env python3
"""Local Chromium smoke for the click calibration UI, using provided private inputs."""
import argparse
import json
from pathlib import Path

from playwright.sync_api import sync_playwright
from validate_clicked_profile import validate_profile


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("raster",type=Path);p.add_argument("--click-plan",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--chromium",type=Path,default=Path("/usr/bin/chromium"))
    p.add_argument("--private-local",action="store_true")
    a=p.parse_args()
    if not a.private_local or a.out.exists():
        p.error("explicit --private-local and fresh export path required")
    src=json.loads(a.click_plan.read_text())
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=str(a.chromium),headless=True)
        page=browser.new_page(viewport={"width":1480,"height":1000},accept_downloads=True)
        errors=[]
        page.on("pageerror",lambda e:errors.append(str(e)))
        page.goto(Path(__file__).with_name("calibrate_clicks.html").resolve().as_uri())
        page.locator("#image").set_input_files(str(a.raster.resolve()))
        page.locator("#canvas").wait_for(state="visible")
        dims=src["frame_size"]
        for k,v in zip(("left","top","right","bottom"),src["viewport_xyxy_px"]):
            page.locator("#"+k).fill(str(v));page.locator("#"+k).press("Tab")
        page.locator("#rows").select_option(str(src["board"]["rows"]))
        page.locator("#parity").select_option(str(src["board"]["shifted_parity"]))
        canvas=page.locator("#canvas")
        def click(x,y):
            b=canvas.bounding_box()
            canvas.click(position={"x":x*b["width"]/dims[0],"y":y*b["height"]/dims[1]})
        for row in src["board"]["anchors"]:
            page.locator("#mode").select_option(row["role"])
            page.get_by_role("button",name=f"{row['row']}:{row['col']}",exact=True).click()
            click(*row["px"])
        page.locator("#mode").select_option("bench")
        # Exercise both a sparse bench and the complete board. It is safe to
        # omit bench slots with no direct visible support.
        for slot in src.get("bench_slots",[])[:1]:
            page.locator("#side").select_option(slot["region"])
            page.locator("#slot").fill(str(slot["screen_slot"]));page.locator("#slot").press("Tab")
            for xy in slot["polygon_px"]:
                click(*xy)
        assert not errors,errors
        assert page.locator("#save").is_enabled(),page.locator("#qual").inner_text()
        with page.expect_download() as job:
            page.locator("#save").click()
        job.value.save_as(a.out)
        browser.close()
    checked=validate_profile(a.raster,json.loads(a.out.read_text()))
    print(json.dumps(checked,indent=2,allow_nan=False))


if __name__=="__main__":
    main()
