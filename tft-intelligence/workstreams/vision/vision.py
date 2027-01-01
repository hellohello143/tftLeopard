#!/usr/bin/env python3
"""Offline calibrated video evidence extractor. No game hooks, network, audio or autonomous play."""
import argparse, csv, hashlib, io, json, math, os, re, subprocess, sys, threading
from collections import deque
from fractions import Fraction
from pathlib import Path
from queue import Queue
import numpy as np
from PIL import Image, ImageOps

VERSION = "tft-vision/0.3.1"
def sha(path):
    h=hashlib.sha256()
    with open(path,'rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''): h.update(b)
    return h.hexdigest()
def jsonout(x): return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False)

def samples(path, step):
    """One FFmpeg process. Exact display timestamps from showinfo on selected frames; PPM framing supports variable dimensions."""
    if not path.is_file() or path.suffix.lower() not in {'.mp4','.mkv','.webm','.mov'}: raise ValueError('Expected existing local MP4/MOV/MKV/WebM file')
    if not math.isfinite(step) or step<=0 or step>60: raise ValueError('interval must be >0 and <=60 seconds')
    filt=f"select='isnan(prev_selected_t)+gte(t-prev_selected_t,{step:.9f}-0.0000001)',format=rgb24,showinfo"
    args=['ffmpeg','-hide_banner','-nostdin','-xerror','-v','info','-nostats','-copyts','-noautorotate','-protocol_whitelist','file,pipe','-format_whitelist','mov,matroska,webm','-i',str(path.resolve()),'-map','0:V:0','-an','-sn','-dn','-vf',filt,'-fps_mode','passthrough','-c:v','ppm','-threads','1','-f','image2pipe','pipe:1']
    proc=subprocess.Popen(args,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    q=Queue(); err=deque(maxlen=8)
    def logs():
        base=None
        try:
            for b in proc.stderr:
                s=b.decode('utf8',errors='replace')
                if 'showinfo' in s and 'config in time_base:' in s:
                    base=Fraction(re.search(r'time_base:\s*(\d+/\d+)',s).group(1))
                if 'showinfo' in s:
                    m=re.search(r'\bn:\s*(\d+)\s+pts:\s*(-?\d+)',s)
                    if m:q.put((int(m[1]),int(m[2]),base))
                elif 'error' in s.lower(): err.append(s.strip())
        finally:q.put(None)
    thread=threading.Thread(target=logs,daemon=True); thread.start()
    try:
        while True:
            marker=proc.stdout.readline()
            if not marker:break
            if marker!=b'P6\n':raise ValueError('Malformed PPM frame')
            w,h=map(int,proc.stdout.readline().split())
            if min(w,h)<1 or w*h>4096*4096 or proc.stdout.readline().strip()!=b'255':raise ValueError('Unsupported dimensions or sample depth')
            b=proc.stdout.read(w*h*3)
            if len(b)!=w*h*3:raise ValueError('Truncated decoder output')
            ts=q.get(timeout=30)
            if ts is None or not ts[2]:raise ValueError('Missing frame PTS or time base')
            yield ts[1],ts[2],Image.frombytes('RGB',(w,h),b)
        if proc.wait(timeout=30):raise ValueError('Decode failed: '+'; '.join(err))
        if q.get(timeout=5) is not None:raise ValueError('Frame/PTS count mismatch')
    finally:
        if proc.poll() is None:proc.kill()
        proc.wait(); proc.stdout.close(); thread.join(5); proc.stderr.close()

def validate_rect(rect):
    if not isinstance(rect,list) or len(rect)!=4 or not all(type(v) in (float,int) and math.isfinite(v) for v in rect) or not(0<=rect[0]<rect[2]<=1 and 0<=rect[1]<rect[3]<=1):raise ValueError('Expected normalized XYXY nonempty rectangle')
    return rect
def pix(rect,outer):
    a,b,c,d=validate_rect(rect);x,y,X,Y=outer
    return [x+math.floor(a*(X-x)), y+math.floor(b*(Y-y)),x+math.ceil(c*(X-x)),y+math.ceil(d*(Y-y))]
def overlap(a,b):
    return min(a[2],b[2])>max(a[0],b[0]) and min(a[3],b[3])>max(a[1],b[1])
def board_point(corners,row,col,rows,cols,stagger):
    """Homography from unit board rectangle into calibrated viewport. Corner order TL,TR,BR,BL; odd rows shift right."""
    if not(0<=row<rows and 0<=col<cols): raise ValueError('Cell out of bounds')
    dst=np.array(corners,float)
    if dst.shape!=(4,2) or not np.isfinite(dst).all() or (dst<0).any() or (dst>1).any():raise ValueError('Invalid corners')
    src=((0,0),(1,0),(1,1),(0,1));A=[];B=[]
    for (x,y),(u,v) in zip(src,dst):
        A.extend([[x,y,1,0,0,0,-u*x,-u*y],[0,0,0,x,y,1,-v*x,-v*y]]);B.extend([u,v])
    M=np.r_[np.linalg.solve(A,B),1].reshape((3,3))
    p=M@np.array([(col+.5+(row%2)*stagger)/(cols+stagger),(row+.5)/rows,1.])
    if abs(p[-1])<1e-9:raise ValueError('Singular board calibration')
    return (p[:2]/p[-1]).tolist()
def evidence_box(im,rect):
    crop=im.crop(rect); h=hashlib.sha256();h.update(f"RGB:{crop.width}x{crop.height}:".encode());h.update(crop.tobytes())
    return crop, h.hexdigest()
def ocr(crop,conf):
    img=ImageOps.expand(ImageOps.grayscale(crop).resize((crop.width*2,crop.height*2)),12,fill='white')
    bio=io.BytesIO();img.save(bio,format='PNG')
    try:
        p=subprocess.run(['tesseract','stdin','stdout','--psm','7','-l',conf.get('lang','eng'),'tsv'],input=bio.getvalue(),capture_output=True,timeout=12)
        if p.returncode: return None,None,'ocr_engine_error'
        try:
            reader=csv.DictReader(io.StringIO(p.stdout.decode('utf8')),delimiter='\t')
            headers=reader.fieldnames or []
            if len(headers)!=len(set(headers)) or not {'level','text','conf'}<=set(headers):
                return None,None,'ocr_engine_error'
            tokens=[]
            for r in reader:
                if None in r or any(v is None for v in r.values()) or r['level'] not in ('1','2','3','4','5'):
                    return None,None,'ocr_engine_error'
                if r['level']=='5' and r['text'].strip():
                    score=float(r['conf'])
                    if not math.isfinite(score) or not 0<=score<=100:
                        return None,None,'ocr_engine_error'
                    tokens.append((r['text'].strip(),score))
        except (ValueError,csv.Error):
            return None,None,'ocr_engine_error'
        if not tokens:return None,None,'no_legible_token'
        val=' '.join(t for t,_ in tokens); score=min(s for _,s in tokens)/100
        if score<conf.get('min_score',.60):return None,score,'low_ocr_score'
        if len(val)>64 or not re.fullmatch(conf.get('pattern',r'[0-9]+'),val): return None,score,'outside_field_grammar'
        return val,score,None
    except (OSError,subprocess.TimeoutExpired): return None,None,'ocr_engine_unavailable'
STATIC_TEMPLATE_CACHE_LIMIT = 256

def _template32(image):
    # RGB channels are integers in [0,255]. Signed int16 subtraction
    # and absolute value cannot overflow; mean still accumulates float64.
    # Preserve the original float conversion for other Pillow modes.
    dtype=np.int16 if image.mode=="RGB" else float
    return np.asarray(image.resize((32,32),Image.Resampling.BILINEAR),dtype=dtype)
def _template_score32(a,b):
    return 1.-float(np.mean(np.abs(a-b)))/255.
def template_score(crop,template):
    return _template_score32(_template32(crop),_template32(template))
def prepare_field(field, directory, source_class, references, *, template32_cache=None):
    """Check the calibration once, sharing decoded reference assets across cells."""
    kind = field.get("kind")
    if kind not in ("ocr", "template", "region"):
        raise ValueError("Unknown field extractor")
    validate_rect(field["rect"])
    if "preprocess" in field and (kind != "ocr" or field["preprocess"] not in ("native", "hud", "hud_light")):
        raise ValueError("Expected native, hud or hud_light preprocessing for OCR only")
    radius = field.get("search_radius_px", 0)
    if type(radius) is not int or not 0 <= radius <= 12 or (radius and kind != "template"):
        raise ValueError("Template search radius must be an integer from 0 to 12 pixels")
    for key in ("min_score", "min_margin"):
        v = field.get(key, 0)
        if type(v) not in (int, float) or not 0 <= v <= 1:
            raise ValueError(f"Invalid {key}")
    if kind != "template":
        return
    templates = field.get("templates")
    if not isinstance(templates, dict) or not templates:
        raise ValueError("No reference templates")
    field.pop("_templates32",None)
    if template32_cache is not None and not radius:
        field["_templates32"] = []
    field["_templates"] = []
    field["_template_hashes"] = {}
    for ident, name in templates.items():
        if not ident.strip() or not isinstance(name, str) or not name:
            raise ValueError("Invalid template ID or path")
        ref = (directory / name).resolve()
        if not ref.is_relative_to(directory):
            raise ValueError("Template outside calibration directory")
        pinned = field.get("template_sha256", {}).get(ident)
        if source_class == "authorized_gameplay" and not pinned:
            raise ValueError("Real gameplay template references must be hash-pinned")
        if ref not in references:
            data = ref.read_bytes()
            digest = hashlib.sha256(data).hexdigest()
            if pinned and digest != pinned:
                raise ValueError("Reference template digest mismatch")
            with Image.open(io.BytesIO(data)) as image:
                references[ref] = digest, image.convert("RGB")
        digest, target = references[ref]
        if pinned and digest != pinned:
            raise ValueError("Reference template digest mismatch")
        field["_template_hashes"][ident] = digest
        field["_templates"].append((ident, target))
        if "_templates32" in field:
            if ref not in template32_cache and len(template32_cache)<STATIC_TEMPLATE_CACHE_LIMIT:
                a=_template32(target);a.setflags(write=False);template32_cache[ref]=a
            field["_templates32"].append(template32_cache.get(ref))


def _unique_profile_pairs(pairs):
    value={}
    for name,entry in pairs:
        if name in value:
            raise ValueError("Duplicate calibration JSON key")
        value[name]=entry
    return value

def _profile_constant(_):
    raise ValueError("Nonfinite calibration JSON value")

def _profile_float(token):
    value=float(token)
    if not math.isfinite(value):
        raise ValueError("Nonfinite calibration JSON value")
    return value

def read_profile(path, digest, *, cache_static_templates=False):
    if path is None:
        return {}
    data = path.read_bytes()
    profile = json.loads(data, object_pairs_hook=_unique_profile_pairs,
                         parse_constant=_profile_constant, parse_float=_profile_float)
    profile["_cal_sha"] = hashlib.sha256(data).hexdigest()
    if profile.get("asset_sha256") != digest:
        raise ValueError("Calibration profile does not match source digest")
    if profile.get("source_class") not in ("synthetic_fixture", "authorized_gameplay"):
        raise ValueError("Unknown source class")
    size = profile.get("frame_size")
    if not isinstance(size, list) or len(size) != 2 or any(type(v) is not int or v <= 0 for v in size):
        raise ValueError("Missing encoded frame_size")
    end = -1
    references = {}
    template32_cache={} if cache_static_templates else None
    directory = path.parent.resolve()
    for seg in profile["segments"]:
        if not (type(seg["start_us"]) is int and type(seg["end_us"]) is int
                and 0 <= seg["start_us"] < seg["end_us"] and seg["start_us"] >= end):
            raise ValueError("Overlapping or invalid segment intervals")
        end = seg["end_us"]
        validate_rect(seg["viewport"])
        for mask in seg.get("occlusions", []):
            validate_rect(mask)
        if "board_grid" in seg:
            from board_grid import board_fields
            seg.setdefault("fields", []).extend(board_fields(seg["board_grid"]))
        names = set()
        for field in seg.get("fields", []):
            name = field.get("field")
            if not isinstance(name, str) or not name.strip():
                raise ValueError("Missing field name")
            if name in names:
                raise ValueError("Duplicate field in segment")
            names.add(name)
            prepare_field(field, directory, profile["source_class"], references, template32_cache=template32_cache)
    return profile


def _read_text(crop, field):
    if field.get("preprocess") == "hud_light":
        from hud_ocr import read_light_hud
        return read_light_hud(crop, field, ocr)
    if field.get("preprocess") == "hud":
        from hud_ocr import read_hud
        return read_hud(crop, field, ocr)
    return ocr(crop, field)


def observe_field(image, viewport, masks, field, *, ocr_cache=None):
    """Return one source-bound observation. Mask checks precede every reader."""
    box = pix(field["rect"], viewport)
    crop, digest = evidence_box(image, box)
    kind = field["kind"]
    obs = dict(field=field["field"], status="unknown", value=None, reason=None,
               method=kind, bbox_xyxy_px=box, roi_rgb_sha256=digest,
               raw_score=None, probability=None)
    if kind == "template":
        obs["reference_assets_sha256"] = field["_template_hashes"]
    if any(overlap(box, mask) for mask in masks):
        obs["reason"] = "declared_occlusion"
    elif kind == "region":
        obs["reason"] = "detector_not_installed"
    elif kind == "ocr":
        if field.get("preprocess") in ("hud", "hud_light"):
            obs["method"] = "ocr_" + field["preprocess"]
        if ocr_cache is None:
            value, score, reason = _read_text(crop, field)
        else:
            value, score, reason = ocr_cache.read(crop, digest, field, _read_text)
        obs.update(value=value, raw_score=score, reason=reason)
    elif field.get("search_radius_px", 0):
        from icon_search import search_icon
        radius = field["search_radius_px"]
        window = [box[0]-radius, box[1]-radius, box[2]+radius, box[3]+radius]
        obs["method"] = "template_search"
        if (window[0] < viewport[0] or window[1] < viewport[1]
                or window[2] > viewport[2] or window[3] > viewport[3]):
            obs["reason"] = "search_outside_viewport"
        elif any(overlap(window, mask) for mask in masks):
            obs["reason"] = "search_window_occluded"
        else:
            match, value, score, reason = search_icon(
                image, box, field["_templates"], radius,
                field.get("min_score", .94), field.get("min_margin", .035))
            obs.update(value=value, raw_score=round(score, 6), reason=reason,
                       search_window_xyxy_px=window, search_rgb_sha256=evidence_box(image, window)[1],
                       bbox_xyxy_px=match, roi_rgb_sha256=evidence_box(image, match)[1])
    else:
        prepared=field.get("_templates32")
        if prepared is None:
            scores = sorted(((template_score(crop, target), ident)
                             for ident, target in field["_templates"]), reverse=True)
        else:
            a=_template32(crop)
            scores=sorted(((_template_score32(a,prepared[i] if prepared[i] is not None else _template32(target)),ident)
                           for i,(ident,target) in enumerate(field["_templates"])),reverse=True)
        score, ident = scores[0]
        obs["raw_score"] = round(score, 6)
        if score < field.get("min_score", .94):
            obs["reason"] = "low_template_similarity"
        elif (all(lo == hi for lo, hi in crop.getextrema())
              or len(scores) > 1 and (score == scores[1][0]
                                     or score - scores[1][0] < field.get("min_margin", .035))):
            obs["reason"] = "ambiguous_templates"
        else:
            obs["value"] = ident
    if obs["value"] is not None:
        obs["status"] = "machine_candidate"
    return obs


def _sequential_segments(segments):
    # Forward-only cursor for validated chronological intervals.
    idx=0
    def lookup(us):
        nonlocal idx
        while idx<len(segments) and segments[idx]['end_us']<=us:
            idx+=1
        if idx<len(segments) and segments[idx]['start_us']<=us<segments[idx]['end_us']:
            return segments[idx]
        return None
    return lookup

def _source_stamp(path):
    st=path.stat()
    return st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns,st.st_ctime_ns

def decode(path, profile_path, interval, *, cache_entries=128, cache_static_templates=False, sequential_segments=False):
    from ocr_cache import OcrCache
    ocr_cache = OcrCache(cache_entries) if cache_entries else None
    source_stamp=_source_stamp(path)
    asset=sha(path); p=read_profile(profile_path,asset,cache_static_templates=cache_static_templates); prev=None; first=None; last=None
    lookup=_sequential_segments(p.get('segments',[])) if sequential_segments else None
    if _source_stamp(path)!=source_stamp:raise ValueError('Source video changed before decoding')
    for ordinal,(pts,base,im) in enumerate(samples(path,interval)):
        t=round(pts*base*1000000); first=t if first is None else first; us=t-first
        if last is not None and t<=last:raise ValueError('Non-increasing presentation time; split the source span')
        last=t;size=im.size; outer=[0,0,*size];seg=lookup(us) if lookup is not None else next((s for s in p.get('segments',[]) if s['start_us']<=us<s['end_us']),None)
        thumb=np.array(im.convert('L').resize((32,18)),dtype=float)
        diff=float(abs(thumb-prev).mean()/255) if prev is not None else None;prev=thumb
        row={'schema_version':VERSION,'source_class':p.get('source_class','unreviewed_local'),'asset_sha256':asset,'calibration_sha256':None if not profile_path else p.get('_cal_sha'),'sample_index':ordinal,'pts':pts,'time_base':str(base),'source_time_us':t,'elapsed_us':us,'frame_size':size,'view':'unknown','calibration_status':'no_matching_reviewed_interval','segment_id':None,'scene_cut_candidate':bool(diff is not None and diff>=.28),'scene_change_score':None if diff is None else round(diff,6),'observations':[]}
        if not seg:yield row;continue
        if list(size)!=p['frame_size']:row['calibration_status']='resolution_mismatch';yield row;continue
        row.update(view=seg['view'],segment_id=seg['segment_id'],calibration_status='manually_reviewed_interval')
        viewport=pix(seg['viewport'],outer); masks=[pix(m,viewport) for m in seg.get('occlusions',[])]
        row['viewport_xyxy_px']=viewport
        row["observations"] = [observe_field(im, viewport, masks, field, ocr_cache=ocr_cache) for field in seg.get("fields", [])]
        yield row
    if _source_stamp(path)!=source_stamp:raise ValueError('Source video changed during decoding')

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('video',type=Path);ap.add_argument('--profile',type=Path);ap.add_argument('--interval',type=float,default=1.0);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
    count=0;tmp=a.out.with_name(a.out.name+'.partial')
    try:
        with tmp.open('x',encoding='utf8') as f:
            for r in decode(a.video,a.profile,a.interval):
                f.write(jsonout(r)+'\n');count+=1
        if not count:raise ValueError('No decodable timestamped video frames')
        # Same-directory hard-link publication is atomic and cannot overwrite
        # an output that appears while extraction is running. If it fails,
        # retain the clearly marked partial file for inspection.
        try:
            os.link(tmp,a.out)
        except FileExistsError as exc:
            raise ValueError('Output exists; choose new path') from exc
        tmp.unlink()
        print(jsonout({'records':count,'output':a.out.name,'version':VERSION}))
    except Exception:
        # Retain partial result as a clearly marked failure, never as a release.
        raise
if __name__=='__main__':main()
