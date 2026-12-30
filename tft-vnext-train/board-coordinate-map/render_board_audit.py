#!/usr/bin/env python3
"""Owner-local board geometry audit; never publishes or fetches screenshot pixels."""
import argparse
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from replay_reviewed import validate_raster


INK = "#e7f0f3"
MUTED = "#a8b9c6"
GREEN = "#8afaad"
ORANGE = "#ffd294"
PINK = "#ff91ae"
BLUE = "#8acdfa"
PANEL = "#13212c"


def font(size, variant="plain"):
    names = {"plain":"DejaVuSans.ttf","bold":"DejaVuSans-Bold.ttf","mono":"DejaVuSansMono-Bold.ttf"}
    try:
        return ImageFont.truetype(names[variant],size)
    except OSError:
        return ImageFont.load_default(size=size)


def label(d,xy,text,fill=INK,sz=15,variant="plain",anchor=None):
    d.text(xy,text,font=font(sz,variant),fill=fill,anchor=anchor)


def pill(d,xy,text,ink,fill="#1e3441",sz=14):
    x,y=xy
    f=font(sz,"mono")
    w=int(d.textlength(text,font=f))+18
    d.rounded_rectangle((x,y,x+w,y+23),radius=5,fill=fill)
    d.text((x+9,y+11),text,font=f,fill=ink,anchor="lm")
    return w


def render(result, case, raster, output, title):
    p=case["profile"]
    sha,_=validate_raster(raster,p)
    m=result["mapping"]
    if m["source_sha256"]!=sha or m["calibration_status"]!="accepted":
        raise ValueError("audit requires exact source and accepted reviewed calibration")
    with Image.open(raster) as im:
        im=im.convert("RGB")
    l,t,r,b=map(int,m["viewport_xyxy_px"])
    im=im.crop((l,t,r,b))
    pic_w=1048
    scale=pic_w/(r-l)
    pic_h=round((b-t)*scale)
    frame=im.resize((pic_w,pic_h),Image.Resampling.LANCZOS)
    marks=Image.new("RGBA",frame.size)
    d=ImageDraw.Draw(marks)
    to_pic=lambda v: ((v[0]-l)*scale,(v[1]-t)*scale)
    for cell in m["calibration"]["cells"]:
        vertices=[to_pic(v) for v in cell["polygon_px"]]
        inside=cell["inside_reviewed_support"]
        color=(98,236,209,218) if inside else (155,171,186,140)
        fill=(44,155,145,43) if inside else (110,120,130,28)
        d.polygon(vertices,fill=fill)
        d.line(vertices+[vertices[0]],fill=color,width=2)
        x,y=to_pic(cell["center_xy_px"])
        tag=f'{cell["screen_row"]}:{cell["screen_col"]}'
        d.rounded_rectangle((x-15,y-16,x+15,y-1),radius=4,fill=(12,25,30,202))
        d.text((x,y-8),tag,font=font(11,"mono"),fill="#b9faee",anchor="mm")
    for slot in m["bench_geometry"]:
        points=[to_pic(v) for v in slot["polygon_px"]]
        d.polygon(points,fill=(32,108,162,45))
        d.line(points+[points[0]],fill=(111,197,255,224),width=2)
        x,y=points[0]
        d.text((x+3,y+2),f'B{slot["screen_slot"]}',font=font(12,"mono"),
               fill="#ddf2ff",stroke_width=2,stroke_fill="#182331")
    for i,o in enumerate(result["review_outcomes"],1):
        point=o["position"]["point_xy_px"]
        if point is None:
            continue
        x,y=to_pic(point)
        color={"matched":GREEN,"withheld":ORANGE,"correctly withheld":PINK}.get(o["outcome"],"#ff5d76")
        d.ellipse((x-7,y-7,x+7,y+7),outline=color,width=3)
        d.line((x-4,y,x+4,y),fill=color,width=1)
        d.line((x,y-4,x,y+4),fill=color,width=1)
        d.rounded_rectangle((x+8,y+4,x+29,y+23),radius=5,fill="#152330",outline=color,width=1)
        d.text((x+18.5,y+13),str(i),font=font(11,"mono"),fill=color,anchor="mm")
    frame=Image.alpha_composite(frame.convert("RGBA"),marks).convert("RGB")
    max_h=max(pic_h,595)
    page=Image.new("RGB",(1548,155+max_h+165),"#09141c")
    d=ImageDraw.Draw(page)
    d.line((32,26,1516,26),fill="#4fa996",width=2)
    label(d,(34,44),"TFT LEOPARD   /   VISION LAB",MUTED,14,"mono")
    label(d,(32,71),"Board coordinates",INK,42,"bold")
    pill(d,(1010,53),"MANUALLY CALIBRATED",GREEN)
    pill(d,(1250,53),"SOURCE-LOCAL AUDIT",BLUE)
    label(d,(34,121),title,MUTED,17)
    page.paste(frame,(32,155))
    d=ImageDraw.Draw(page)
    d.rectangle((32,155,32+pic_w,155+pic_h),outline="#51657a",width=1)
    x0=1101;y0=155
    d.rounded_rectangle((x0,y0,1516,y0+max_h),radius=9,fill=PANEL,outline="#2a4557")
    label(d,(x0+22,y0+20),"CONTACTS",INK,17,"bold")
    label(d,(x0+22,y0+47),"CELL / BENCH INDEX   •   REVIEW OUTCOME",MUTED,11,"mono")
    y=y0+78
    for i,row in enumerate(result["review_outcomes"],1):
        o=row["position"]; c=o["cell"]
        disposition=row["outcome"]
        color={"matched":GREEN,"withheld":ORANGE,"correctly withheld":PINK}.get(disposition,"#ff5d76")
        tag=f'{i:02d}'
        pill(d,(x0+20,y),tag,color,"#203544",12)
        name=o["observation_id"].replace("-"," ").capitalize()
        label(d,(x0+62,y+2),name,INK,14,"bold")
        if c is not None:
            loc=("Bench "+str(c["screen_slot"])) if c["region"]!="board" else f'Row {c["screen_row"]}, col {c["screen_col"]}'
        elif disposition=="withheld":
            loc="Boundary ambiguity: no cell admitted"
        else:
            loc="Dragged: no deployment attributed"
        label(d,(x0+62,y+21),loc,color,13)
        y+=51
    yb=155+max_h+20
    d.line((32,yb,1516,yb),fill="#355368",width=1)
    a=m["calibration"]
    label(d,(34,yb+17),f'7 × 4 shown   /   {a["withheld_count"]} withheld centers   /   {a["withheld_rmse_px"]:.2f} px reprojection RMSE',INK,17,"bold")
    label(d,(34,yb+47),"Row 0 is the near/back row. Column 0 is screen-left. B0–B8 are separately reviewed bench slots.",MUTED,15)
    label(d,(34,yb+75),"Dots are manually reviewed contacts, not automated unit detections. No unit names, empty tiles or whole-match timeline inferred.",MUTED,14)
    if output.exists():
        raise FileExistsError(output)
    page.save(output,format="PNG",optimize=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("raster",type=Path);p.add_argument("--case",type=Path,required=True)
    p.add_argument("--private-replay",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True);p.add_argument("--title",required=True)
    p.add_argument("--private-local",action="store_true")
    a=p.parse_args()
    if not a.private_local:
        p.error("explicit --private-local required")
    render(json.loads(a.private_replay.read_text()),json.loads(a.case.read_text()),a.raster,a.out,a.title)


if __name__=="__main__":
    main()
