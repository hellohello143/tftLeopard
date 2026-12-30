"""Metadata-first validator for an authorized user-provided Roboflow COCO ZIP.
No extraction, no code execution, no pixel bytes in output, no automatic training/rights grant.
"""
from __future__ import annotations
import argparse, hashlib, io, json, math, stat, zipfile
from collections import defaultdict
from pathlib import Path, PurePosixPath
from PIL import Image

MAX_JSON=100*1024*1024
MAX_IMAGE=32*1024*1024
MAX_TOTAL=20*1024**3
MAX_FILES=150000
def digest_file(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for chunk in iter(lambda:f.read(2**20),b''):h.update(chunk)
    return h.hexdigest()

def safe_name(n):
    q=PurePosixPath(n)
    if q.is_absolute() or '\\' in n or any(x=='..' for x in q.parts) or '\x00' in n:raise ValueError(f'Unsafe ZIP member name: {n!r}')
    return q

def source_split(path):
    matches=[x for x in path.parts if x in {'train','valid','val','test'}]
    return matches[-1] if matches else None

def inspect_archive(archive,source_id,version,declared_license):
    p=Path(archive)
    metadata={'source_id':source_id,'source_version':version,'source_declared_license':declared_license,'archive_sha256':digest_file(p),'archive_bytes':p.stat().st_size,'permission_status':'metadata_only_pending_human_rights_clearance','pixels_exported':False,'auto_training_allowed':False,'coordinate_convention':'source-pixel xyxy half-open, no transform','notes':'Source annotations are unreviewed and may not be complete. Preserve creator/session/match groups and separate genuine capture from augmented renders.'}
    source_images=[];boxes=[];categories=[];errors=[];groups=defaultdict(list)
    with zipfile.ZipFile(p) as z:
        info=z.infolist()
        if len(info)>MAX_FILES or sum(i.file_size for i in info)>MAX_TOTAL:raise ValueError('Archive exceeds safety cap')
        members={}
        for inf in info:
            safe_name(inf.filename)
            if stat.S_ISLNK(inf.external_attr>>16):raise ValueError('Symlink entries not allowed')
            if inf.filename in members:raise ValueError('Duplicate archive path')
            if inf.flag_bits&0x1:raise ValueError('Encrypted entry not supported')
            members[inf.filename]=inf
        annotations=sorted([i.filename for i in info if PurePosixPath(i.filename).name=='_annotations.coco.json'])
        if not annotations:raise ValueError('No expected COCO _annotations.coco.json files')
        for anno_path in annotations:
            raw=z.read(anno_path) if members[anno_path].file_size<=MAX_JSON else None
            if raw is None:raise ValueError('COCO annotation JSON exceeds size cap')
            doc=json.loads(raw)
            split=source_split(PurePosixPath(anno_path));parent=PurePosixPath(anno_path).parent
            catlist=doc.get('categories',[])
            cat_byid={x.get('id'):x for x in catlist}
            if len(catlist)!=len(cat_byid) or None in cat_byid:raise ValueError('Duplicate/missing COCO category ID')
            categories.extend(dict(source_split=split,source_category_id=c['id'],name=c.get('name'),annotation_file=anno_path,canonical_id=None,production_eligible=False) for c in catlist)
            images_byid={}
            for item in doc.get('images',[]):
                ident=item.get('id')
                if ident is None or ident in images_byid:raise ValueError('Duplicate/missing COCO image ID')
                fn=item.get('file_name')
                if not isinstance(fn,str):raise ValueError('Missing image file_name')
                rel=safe_name(fn); joined=(parent/rel).as_posix()
                actual=joined if joined in members else rel.as_posix() if rel.as_posix() in members else None
                rec=dict(source_split=split,annotation_file=anno_path,source_image_id=ident,source_filename=fn,archive_image_path=actual,
                         declared_width=item.get('width'),declared_height=item.get('height'),game_patch=None,match_id=None,rights_verified=False,production_eligible=False)
                try:
                    if actual is None:raise ValueError('missing source pixel member')
                    inf=members[actual]
                    if not 0<inf.file_size<=MAX_IMAGE:raise ValueError('image size exceeds cap or empty')
                    data=z.read(actual)
                    with Image.open(io.BytesIO(data)) as im:
                        sz=im.size;fmt=im.format
                        if sz[0]<=0 or sz[1]<=0 or sz[0]*sz[1]>50_000_000:raise ValueError('decoded raster exceeds pixel cap')
                        im.verify()
                    with Image.open(io.BytesIO(data)) as im:im.load()
                    if fmt not in ('JPEG','PNG','WEBP','BMP','TIFF'):raise ValueError('unsupported still format')
                    if tuple(sz)!=(item.get('width'),item.get('height')):raise ValueError('decoded dimensions mismatch COCO')
                    sha=hashlib.sha256(data).hexdigest()
                    uid=f'{anno_path}#{ident}'
                    rec.update(verified_image=True,sha256=sha,bytes=len(data),width=sz[0],height=sz[1],image_format=fmt,record_id=uid)
                    groups[sha].append({'record_id':uid,'source_split':split})
                except Exception as e:
                    rec.update(verified_image=False,error=str(e));errors.append(dict(kind='image',annotation_file=anno_path,source_id=ident,error=str(e)))
                source_images.append(rec);images_byid[ident]=rec
            seen=set()
            for a in doc.get('annotations',[]):
                aid=a.get('id');iid=a.get('image_id');cid=a.get('category_id');reason=None
                if aid is None or aid in seen:raise ValueError('Duplicate/missing COCO annotation ID')
                seen.add(aid)
                img=images_byid.get(iid);cat=cat_byid.get(cid);b=a.get('bbox')
                if not img or not img.get('verified_image'):reason='missing_or_unverified_image'
                elif not cat:reason='unknown_category'
                elif not isinstance(b,list) or len(b)!=4 or any(type(v) not in (int,float) or not math.isfinite(v) for v in b):reason='invalid_bbox'
                else:
                    x,y,w,h=map(float,b)
                    if min(x,y)<0 or w<=0 or h<=0 or x+w>img['width']+1e-6 or y+h>img['height']+1e-6:reason='out_of_bounds_or_degenerate_bbox'
                if reason:
                    errors.append(dict(kind='annotation',annotation_file=anno_path,source_id=aid,error=reason));continue
                boxes.append(dict(source_annotation_id=aid,source_image_record_id=img['record_id'],source_image_sha256=img['sha256'],
                    source_category_id=cid,source_category_name=cat.get('name'),bbox_xyxy=[x,y,x+w,y+h],source_split=split,iscrowd=a.get('iscrowd'),annotation_file=anno_path,
                    source_method='unreviewed_coco_export',canonical_id=None,label_set_complete=False,production_eligible=False))
    exact=[{'sha256':k,'members':v,'cross_split':len({x['source_split'] for x in v})>1} for k,v in groups.items() if len(v)>1]
    metadata.update(source_images=len(source_images),verified_images=sum(x['verified_image'] for x in source_images),valid_boxes=len(boxes),error_count=len(errors),
                    source_split_counts={sp:sum(x.get('source_split')==sp for x in source_images) for sp in sorted({x.get('source_split') or 'unknown' for x in source_images})},
                    exact_duplicate_groups=len(exact),cross_split_exact_duplicate_groups=sum(x['cross_split'] for x in exact))
    # Fix nullable source-split summary without promoting unknown to train.
    metadata['source_split_counts']={k:sum((r['source_split'] or 'unknown')==k for r in source_images) for k in metadata['source_split_counts']}
    return {'metadata':metadata,'images':source_images,'boxes':boxes,'categories':categories,'errors':errors,'exact_duplicates':exact}

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('archive',type=Path);ap.add_argument('--source-id',required=True);ap.add_argument('--version',required=True);ap.add_argument('--declared-license',required=True)
    ap.add_argument('--output',type=Path,required=True,help='metadata output JSON path; no images extracted')
    a=ap.parse_args();report=inspect_archive(a.archive,a.source_id,a.version,a.declared_license)
    a.output.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report['metadata'],indent=2))
if __name__=='__main__':main()
