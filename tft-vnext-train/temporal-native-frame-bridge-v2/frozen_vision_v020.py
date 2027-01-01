#!/usr/bin/env python3
"""Offline calibrated video evidence extractor. No game hooks, network, audio or autonomous play."""
import argparse, csv, hashlib, io, json, math, os, re, subprocess, sys, threading
from collections import deque
from fractions import Fraction
from pathlib import Path
from queue import Queue
import numpy as np
from PIL import Image, ImageOps

VERSION = "tft-vision/0.2.0"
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
    args=['ffmpeg','-hide_banner','-nostdin','-v','info','-nostats','-copyts','-noautorotate','-protocol_whitelist','file,pipe','-format_whitelist','mov,matroska,webm','-i',str(path.resolve()),'-map','0:V:0','-an','-sn','-dn','-vf',filt,'-fps_mode','passthrough','-c:v','ppm','-threads','1','-f','image2pipe','pipe:1']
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
    if not isinstance(rect,list) or len(rect)!=4 or not all(isinstance(v,(float,int)) and math.isfinite(v) for v in rect) or not(0<=rect[0]<rect[2]<=1 and 0<=rect[1]<rect[3]<=1):raise ValueError('Expected normalized XYXY nonempty rectangle')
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
        tokens=[(r['text'].strip(),float(r['conf'])) for r in csv.DictReader(io.StringIO(p.stdout.decode('utf8')),delimiter='\t') if r['level']=='5' and r['text'].strip()]
        if not tokens:return None,None,'no_legible_token'
        val=' '.join(t for t,_ in tokens); score=min(s for _,s in tokens)/100
        if score<conf.get('min_score',.60):return None,score,'low_ocr_score'
        if len(val)>64 or not re.fullmatch(conf.get('pattern',r'[0-9]+'),val): return None,score,'outside_field_grammar'
        return val,score,None
    except (OSError,subprocess.TimeoutExpired): return None,None,'ocr_engine_unavailable'
def template_score(crop,template):
    a=np.asarray(crop.resize((32,32),Image.Resampling.BILINEAR),dtype=float)
    b=np.asarray(template.resize((32,32),Image.Resampling.BILINEAR),dtype=float)
    return 1.-float(np.mean(np.abs(a-b)))/255.
def read_profile(path,digest):
    if path is None:return {}
    p=json.loads(path.read_text())
    if p.get('asset_sha256')!=digest:raise ValueError('Calibration profile does not match source digest')
    if p.get('source_class') not in ('synthetic_fixture','authorized_gameplay'):raise ValueError('Unknown source class')
    if not isinstance(p.get('frame_size'),list) or len(p['frame_size'])!=2:raise ValueError('Missing encoded frame_size')
    end=-1
    for seg in p['segments']:
        if not (0<=seg['start_us']<seg['end_us'] and seg['start_us']>=end): raise ValueError('Overlapping or invalid segment intervals')
        end=seg['end_us'];validate_rect(seg['viewport'])
        for mask in seg.get('occlusions',[]):validate_rect(mask)
        fields=set()
        for field in seg.get('fields',[]):
            if field['field'] in fields:raise ValueError('Duplicate field in segment')
            fields.add(field['field']);validate_rect(field['rect'])
            if field['kind'] not in ('ocr','template','region'):raise ValueError('Unknown field extractor')
            if field['kind']=='template':
                if not field.get('templates'):raise ValueError('No reference templates')
                field['_templates']=[];field['_template_hashes']={}
                for ident,name in field['templates'].items():
                    ref=(path.parent/name).resolve()
                    if not ref.is_relative_to(path.parent.resolve()):raise ValueError('Template outside calibration directory')
                    digest_ref=sha(ref);pinned=field.get('template_sha256',{}).get(ident)
                    if p.get('source_class')=='authorized_gameplay' and not pinned:raise ValueError('Real gameplay template references must be hash-pinned')
                    if pinned and digest_ref!=pinned:raise ValueError('Reference template digest mismatch')
                    field['_template_hashes'][ident]=digest_ref
                    with Image.open(ref) as im:field['_templates'].append((ident,im.convert('RGB')))
    return p
def decode(path, profile_path, interval):
    asset=sha(path); p=read_profile(profile_path,asset); prev=None; first=None; last=None
    for ordinal,(pts,base,im) in enumerate(samples(path,interval)):
        t=round(pts*base*1000000); first=t if first is None else first; us=t-first
        if last is not None and t<=last:raise ValueError('Non-increasing presentation time; split the source span')
        last=t;size=im.size; outer=[0,0,*size];seg=next((s for s in p.get('segments',[]) if s['start_us']<=us<s['end_us']),None)
        thumb=np.array(im.convert('L').resize((32,18)),dtype=float)
        diff=float(abs(thumb-prev).mean()/255) if prev is not None else None;prev=thumb
        row={'schema_version':VERSION,'source_class':p.get('source_class','unreviewed_local'),'asset_sha256':asset,'calibration_sha256':None if not profile_path else p.get('_cal_sha'),'sample_index':ordinal,'pts':pts,'time_base':str(base),'source_time_us':t,'elapsed_us':us,'frame_size':size,'view':'unknown','calibration_status':'no_matching_reviewed_interval','segment_id':None,'scene_cut_candidate':bool(diff is not None and diff>=.28),'scene_change_score':None if diff is None else round(diff,6),'observations':[]}
        if profile_path:
            if not p.get('_cal_sha'):p['_cal_sha']=sha(profile_path)
            row['calibration_sha256']=p['_cal_sha']
        if not seg:yield row;continue
        if list(size)!=p['frame_size']:row['calibration_status']='resolution_mismatch';yield row;continue
        row.update(view=seg['view'],segment_id=seg['segment_id'],calibration_status='manually_reviewed_interval')
        viewport=pix(seg['viewport'],outer); masks=[pix(m,viewport) for m in seg.get('occlusions',[])]
        row['viewport_xyxy_px']=viewport
        for field in seg.get('fields',[]):
            box=pix(field['rect'],viewport);name=field['field']; crop,ch=evidence_box(im,box)
            obs={'field':name,'status':'unknown','value':None,'reason':None,'method':field['kind'],'bbox_xyxy_px':box,'roi_rgb_sha256':ch,'raw_score':None,'probability':None}
            if field['kind']=='template':obs['reference_assets_sha256']=field['_template_hashes']
            if any(overlap(box,m) for m in masks):obs['reason']='declared_occlusion'
            elif field['kind']=='region': obs['reason']='detector_not_installed'
            elif field['kind']=='ocr':
                v,s,r=ocr(crop,field);obs.update(value=v,raw_score=s,reason=r)
                if v is not None:obs['status']='machine_candidate'
            else:
                scores=sorted(((template_score(crop,target),ident) for ident,target in field['_templates']),reverse=True)
                s,ident=scores[0];obs['raw_score']=round(s,6)
                if s<field.get('min_score',.94):obs['reason']='low_template_similarity'
                elif len(scores)>1 and s-scores[1][0]<field.get('min_margin',.035):obs['reason']='ambiguous_templates'
                else:obs.update(status='machine_candidate',value=ident)
            row['observations'].append(obs)
        yield row

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('video',type=Path);ap.add_argument('--profile',type=Path);ap.add_argument('--interval',type=float,default=1.0);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
    count=0;tmp=a.out.with_name(a.out.name+'.partial')
    try:
        with tmp.open('x',encoding='utf8') as f:
            for r in decode(a.video,a.profile,a.interval):
                f.write(jsonout(r)+'\n');count+=1
        if not count:raise ValueError('No decodable timestamped video frames')
        if a.out.exists():raise ValueError('Output exists; choose new path')
        tmp.rename(a.out)
        print(jsonout({'records':count,'output':a.out.name,'version':VERSION}))
    except Exception:
        # Retain partial result as a clearly marked failure, never as a release.
        raise
if __name__=='__main__':main()
