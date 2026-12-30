#!/usr/bin/env python3
"""Convert pinned RF100 label text and image pointer hashes into a local label reference.
No pixels are downloaded. Source-derived annotations are kept apart from match records.
Usage: python import_rf100.py /path/to/sparse-clone /path/to/output
"""
import argparse, collections, csv, hashlib, json, pathlib, re, subprocess, shutil, sys
SOURCE="https://huggingface.co/datasets/LibreYOLO/team-fight-tactics"
REV="bb86f9450fffa8b0ad4a012b9c41ef7487341aa7"
def git(repo,*args):
    return subprocess.check_output(["git","-C",str(repo),*args])
def main():
    ap=argparse.ArgumentParser(); ap.add_argument("repo",type=pathlib.Path); ap.add_argument("out",type=pathlib.Path); a=ap.parse_args()
    assert git(a.repo,"rev-parse","HEAD").decode().strip()==REV,"revision mismatch"
    out=a.out;out.mkdir(parents=True,exist_ok=True)
    classes=[line[2:] for line in (a.repo/"data.yaml").read_text().splitlines() if line.startswith("- ")]
    assert len(classes)==59
    tree={}
    for line in git(a.repo,"ls-tree","-r",REV).decode().splitlines():
        mode,typ,oid=line.split("\t")[0].split(); path=line.split("\t",1)[1];tree[path]=oid
    imagepaths=[p for p in tree if re.match(r"^(train|valid|test)/images/",p)]
    labelpaths=[p for p in tree if re.match(r"^(train|valid|test)/labels/",p)]
    assert len(imagepaths)==len(labelpaths)==1581
    images={p.replace("/images/","/labels/").rsplit(".",1)[0]+".txt":p for p in imagepaths};assert set(images)==set(labelpaths)
    # Read Git LFS pointers only (never fetch assets).
    proc=subprocess.Popen(["git","-C",str(a.repo),"cat-file","--batch"],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
    rows=[];boxes=[]; counts=collections.Counter(); class_counts=collections.Counter(); imagehash_splits=collections.defaultdict(set)
    for labelpath in sorted(labelpaths):
        imagepath=images[labelpath]; split=labelpath.split("/")[0]; raw=(a.repo/labelpath).read_bytes()
        assert hashlib.sha1(f"blob {len(raw)}\\0".replace("\\0","\0").encode()+raw).hexdigest()==tree[labelpath],labelpath
        proc.stdin.write((tree[imagepath]+"\n").encode());proc.stdin.flush()
        head=proc.stdout.readline().decode().split(); assert head[1]=="blob" and int(head[2])<1024
        ptr=proc.stdout.read(int(head[2])).decode();assert proc.stdout.read(1)==b"\n"
        h=re.search(r"oid sha256:([0-9a-f]{64})",ptr); size=re.search(r"^size (\d+)$",ptr,re.M)
        assert h and size
        image_sha=h.group(1); imagehash_splits[image_sha].add(split)
        iid="rf100:"+imagepath
        n=0
        for i,line in enumerate(raw.decode().splitlines()):
            if not line.strip():continue
            parts=line.split();assert len(parts)==5,(labelpath,line)
            cls=int(parts[0]);cx,cy,w,hh=map(float,parts[1:])
            assert 0<=cls<len(classes) and 0<w<=1 and 0<hh<=1 and 0<=cx<=1 and 0<=cy<=1
            assert cx-w/2>=-1e-5 and cx+w/2<=1+1e-5 and cy-hh/2>=-1e-5 and cy+hh/2<=1+1e-5,(labelpath,line)
            boxes.append(dict(label_id=f"{iid}#{i+1}",image_id=iid,source_split=split,class_id=cls,class_name=classes[cls],cx=cx,cy=cy,width=w,height=hh,source_line=i+1,annotation_type="external_yolo_reference",patch=None));n+=1;class_counts[classes[cls]]+=1
        counts[split]+=1
        rows.append(dict(image_id=iid,source_split=split,source_image_path=imagepath,source_label_path=labelpath,image_url=f"{SOURCE}/resolve/{REV}/{imagepath}",image_sha256_from_lfs=image_sha,image_bytes_from_lfs=int(size.group(1)),label_sha256=hashlib.sha256(raw).hexdigest(),annotation_count=n,source_revision=REV,source_license="CC-BY-4.0",game_patch=None,match_id=None,asset_downloaded=False))
    proc.stdin.close();assert proc.wait()==0
    for name,records in [("images",rows),("boxes",boxes)]:
        with (out/f"{name}.jsonl").open("w") as fh:
            for r in records:fh.write(json.dumps(r,separators=(",",":"),ensure_ascii=False)+"\n")
    (out/"classes.json").write_text(json.dumps([{"class_id":i,"class_name":c,"annotation_count":class_counts[c]} for i,c in enumerate(classes)],indent=2)+"\n")
    stats={"source":SOURCE,"revision":REV,"license":"CC-BY-4.0","images_referenced":len(rows),"image_pixels_downloaded":0,"annotation_boxes":len(boxes),"classes":len(classes),"classes_nonempty":sum(bool(class_counts[c]) for c in classes),"source_splits":dict(counts),"duplicate_pixel_hash_groups":sum(1 for h,n in collections.Counter(r["image_sha256_from_lfs"] for r in rows).items() if n>1),"cross_split_exact_pixel_hash_groups":sum(len(v)>1 for v in imagehash_splits.values()),"source_split_verified":False,"video_matches":0,"source_patch":None}
    (out/"stats.json").write_text(json.dumps(stats,indent=2)+"\n")
    for name in ("README.dataset.txt","README.roboflow.txt","README.md","data.yaml"):shutil.copyfile(a.repo/name,out/("upstream-"+name))
    print(json.dumps(stats,indent=2))
if __name__=="__main__":main()
