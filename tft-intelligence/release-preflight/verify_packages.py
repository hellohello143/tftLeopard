"""Non-executing source-only multi-manifest verifier. No Git, network or data execution."""
import argparse
import bisect
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import sys

ROOTS={"tft-intelligence","tft-vision-next","tft-vnext-train","tft-progress","tft-public-footage"}
TEXT_SUFFIXES={".py",".md",".json",".js",".css",".html",".c",".txt",".lock",".svg"}
BLOCK_PARTS={"private","secrets","credentials","raw","media","datasets","weights","images","captures","footage","receipts","__pycache__"}
MAX_FILE=2*1024*1024
MAX_FILES=512
MAX_TOTAL=32*1024*1024
MAX_MANIFEST=256*1024
MAX_TREE=16*1024*1024
CAPABILITY_REGISTRY="tft-intelligence/tool-discovery/registry.json"

class Reject(ValueError): pass
def require(ok,msg):
    if not ok:raise Reject(msg)
def hexstr(s,n):
    return type(s)is str and re.fullmatch(r"[a-f0-9]{"+str(n)+"}",s) is not None
def json_data(raw):
    def pairs(seq):
        d=dict(seq);require(len(d)==len(seq),"duplicate JSON member")
        return d
    def bad_constant(_):raise Reject("nonfinite JSON")
    try:return json.loads(raw,object_pairs_hook=pairs,parse_constant=bad_constant)
    except (ValueError,UnicodeError,RecursionError):raise Reject("invalid JSON") from None

def normalized(path):
    require(type(path)is str and 0<len(path)<=240 and re.fullmatch(r"[A-Za-z0-9_./-]+",path),"invalid path token")
    parts=path.split("/")
    require(all(x and x not in (".","..") and not x.startswith(".") for x in parts),"invalid path component")
    return "/".join(parts)

def public_path(path):
    p=normalized(path);parts=p.split("/")
    require(parts[0] in ROOTS and len(parts)>1 and PurePosixPath(p).suffix in TEXT_SUFFIXES,"not approved text-source path")
    require(not any(x.lower() in BLOCK_PARTS or x.lower().startswith(("private-","private_","secret-","secret_")) for x in parts),"restricted path")
    return p

def dependency_path(manifest,relative,parent=False):
    require(type(relative)is str and 0<len(relative)<=220 and re.fullmatch(r"[A-Za-z0-9_./-]+",relative),"invalid dependency path")
    result=list(PurePosixPath(manifest).parts[:-1])
    if parent:result.pop()
    for x in relative.split("/"):
        require(x and x!="." and (x==".." or not x.startswith(".")),"invalid dependency path")
        if x=="..":
            require(len(result)>1,"dependency escapes source root")
            result.pop()
        else:result.append(x)
    return public_path("/".join(result))

def safe_open(rootfd,path,limit):
    # Directory-descriptor walk: no symlink following, including parent dirs.
    fd=os.dup(rootfd)
    parts=path.split("/")
    try:
        for x in parts[:-1]:
            new=os.open(x,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=fd)
            os.close(fd);fd=new
        f=os.open(parts[-1],os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=fd)
        try:
            before=os.fstat(f)
            require(stat.S_ISREG(before.st_mode) and 0<=before.st_size<=limit,"file not regular or exceeds size bound")
            with os.fdopen(os.dup(f),"rb") as stream:raw=stream.read(limit+1)
            after=os.fstat(f)
            require(len(raw)==before.st_size and (before.st_size,before.st_ino,before.st_mtime_ns,before.st_ctime_ns)==
                    (after.st_size,after.st_ino,after.st_mtime_ns,after.st_ctime_ns),"file changed during read")
            return raw
        finally:os.close(f)
    except OSError:raise Reject("source missing, inaccessible or symlinked") from None
    finally:os.close(fd)

def hashes(b):
    return {"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest(),
            "git_blob_sha1":hashlib.sha1(("blob "+str(len(b))+"\0").encode()+b).hexdigest()}

def pin(e,allow_legacy):
    require(type(e)is dict and set(e) in ({"path","sha256","bytes"},{"path","sha256"}),"invalid manifest file entry")
    require(hexstr(e["sha256"],64),"invalid pinned sha256")
    if "bytes" not in e:require(allow_legacy,"legacy manifest missing byte length")
    else:require(type(e["bytes"])is int and 0<=e["bytes"]<=MAX_FILE,"invalid pinned size")
    return {k:v for k,v in e.items() if k!="path"}

def merge(target,path,meta):
    if path in target:
        require(all(k not in target[path] or target[path][k]==v for k,v in meta.items()),"conflicting pins")
        target[path].update(meta)
        return False
    target[path]=dict(meta)
    require(len(target)<=MAX_FILES,"too many entries")
    return True

def read_manifests(fd,paths,allow_legacy):
    files={};deps={};manifest_metas=[];repeated=0;legacy=0
    require(1<=len(paths)<=24 and len(set(paths))==len(paths),"duplicate or excessive manifest inputs")
    for path in paths:
        p=public_path(path)
        require(re.fullmatch(r"[A-Z0-9.-]*PUBLIC[A-Z0-9.-]*(FILES|ALLOWLIST)\.json",PurePosixPath(p).name) is not None,"not recognized public manifest name")
        raw=safe_open(fd,p,MAX_MANIFEST);doc=json_data(raw)
        require(type(doc)is dict and {"scope","files"}<=doc.keys() and not doc.keys()-{"scope","files","existing_dependency_pins","existing_parent_dependencies"},"unsupported manifest shape")
        require(type(doc["scope"])is str and 1<=len(doc["scope"])<=3200,"invalid manifest scope")
        require(type(doc["files"])is list and 1<=len(doc["files"])<=MAX_FILES,"invalid files list")
        seen=set()
        for e in doc["files"]:
            meta=pin(e,allow_legacy)
            rel=normalized(e["path"])
            x=public_path(str(PurePosixPath(p).parent/rel))
            require(x not in seen and x not in paths,"duplicate or self-referencing manifest entry")
            seen.add(x)
            legacy+=int("bytes" not in meta)
            repeated+=int(not merge(files,x,meta))
        pins=doc.get("existing_dependency_pins",[])
        require(type(pins)is list and len(pins)<=MAX_FILES,"invalid dependency list")
        for e in pins:merge(deps,dependency_path(p,e.get("path") if type(e)is dict else None),pin(e,allow_legacy))
        parent=doc.get("existing_parent_dependencies",{})
        require(type(parent)is dict and len(parent)<=MAX_FILES,"invalid parent dependency map")
        for r,h in parent.items():
            require(hexstr(h,64),"invalid parent dependency sha256")
            merge(deps,dependency_path(p,r,parent=True),{"sha256":h})
        manifest_metas.append({"path":p,**hashes(raw)})
    return files,deps,manifest_metas,repeated,legacy

def text_source(path,raw):
    try:s=raw.decode("utf-8")
    except UnicodeError:raise Reject("not UTF-8 source text") from None
    require("\0" not in s and not s.startswith("version https://git-lfs.github.com/spec/v1"),"binary/LFS placeholder rejected")
    if path.endswith(".svg"):
        require(re.search(r"data\s*:\s*(?:image|audio|video)/",s,re.I) is None,"embedded media in vector file")
    if path.endswith(".json"):return json_data(raw)
    return None

def registry_dependencies(doc):
    require(type(doc)is dict and doc.get("schema_version")==1 and type(doc.get("pins"))is dict and len(doc["pins"])<=MAX_FILES,"invalid capability registry pin map")
    out={}
    for path,e in doc["pins"].items():
        require(type(e)is dict and set(e)=={"bytes","sha256","git_blob_sha1","provenance"} and e["provenance"] in ("published_baseline","pending_dependency"),"invalid capability pin")
        require(hexstr(e["sha256"],64) and hexstr(e["git_blob_sha1"],40) and type(e["bytes"])is int and 0<e["bytes"]<=MAX_FILE,"invalid capability digest or length")
        out[public_path(path)]={k:v for k,v in e.items() if k!="provenance"}
    return out

def trusted_tree(doc):
    require(type(doc)is dict and doc.get("truncated") is False and hexstr(doc.get("sha"),40) and type(doc.get("tree"))is list and len(doc["tree"])<=100000,"complete trusted recursive tree required")
    out={};fold={}
    for e in doc["tree"]:
        require(type(e)is dict and type(e.get("path"))is str and type(e.get("mode"))is str and e.get("type") in ("blob","tree","commit") and hexstr(e.get("sha"),40),"invalid tree entry")
        p=e["path"];parts=p.split("/")
        require(0<len(p)<=1024 and all(x and x not in (".","..") for x in parts) and not any(ord(x)<32 or x=="\\" for x in p),"invalid tree path")
        require(p not in out,"duplicate tree path")
        require((e["type"]=="tree" and e["mode"]=="040000") or
                (e["type"]=="blob" and e["mode"] in ("100644","100755","120000")) or
                (e["type"]=="commit" and e["mode"]=="160000"),"invalid tree entry mode")
        out[p]=e;fold.setdefault(p.casefold(),[]).append(p)
    for p in out:
        parts=p.split("/")
        for i in range(1,len(parts)):
            ancestor="/".join(parts[:i])
            require(ancestor in out and out[ancestor]["type"]=="tree","incomplete recursive tree shape")
    return out,fold,sorted(out)

def tree_check(tree,fold,sorted_paths,path,actual):
    parts=path.split("/")
    for i in range(1,len(parts)+1):
        p="/".join(parts[:i])
        require(all(x==p for x in fold.get(p.casefold(),[])),"case-insensitive path collision")
        if p in tree:
            if i<len(parts):require(tree[p]["type"]=="tree" and tree[p]["mode"]=="040000","upstream non-directory ancestor")
            else:
                e=tree[p]
                require(e["type"]=="blob" and e["mode"] in ("100644","100755") and e["sha"]==actual["git_blob_sha1"],"existing tree path differs or is not regular blob")
                if "size" in e:require(e["size"]==actual["bytes"],"tree size mismatch")
                return "published_identical"
    i=bisect.bisect_left(sorted_paths,path+"/")
    require(i==len(sorted_paths) or not sorted_paths[i].startswith(path+"/"),"existing descendants collide")
    return "absent_in_trusted_tree"

def verify(root,manifests,tree_doc=None,allow_legacy=False):
    fd=os.open(root,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:
        files,deps,manifest_meta,repeated,legacy=read_manifests(fd,manifests,allow_legacy)
        tree,fold,sorted_paths=trusted_tree(tree_doc) if tree_doc is not None else (None,None,None)
        actual={};total=0
        def read(path,expected):
            nonlocal total
            doc=None
            if path not in actual:
                require(len(actual)<MAX_FILES and total<MAX_TOTAL,"combined file/byte limit")
                raw=safe_open(fd,path,min(MAX_FILE,MAX_TOTAL-total));total+=len(raw)
                doc=text_source(path,raw)
                actual[path]=hashes(raw)
            require(all(actual[path].get(k)==v for k,v in expected.items()),"pinned source differs")
            return doc
        for path,e in sorted(files.items()):
            doc=read(path,e)
            if path==CAPABILITY_REGISTRY:
                for dep,pin_meta in registry_dependencies(doc).items():merge(deps,dep,pin_meta)
        # Validate every dependency and merge its pins against candidate metadata.
        for path,e in sorted(deps.items()):read(path,e)
        for path in actual:
            parents=path.split("/")
            for i in range(1,len(parents)):
                require("/".join(parents[:i]) not in actual,"local candidate ancestor collision")
        require(len({p.casefold() for p in actual})==len(actual),"case-insensitive candidate collision")
        records=[];dep_records=[];unresolved=0
        for path in sorted(files):
            info=actual[path]
            status=tree_check(tree,fold,sorted_paths,path,info) if tree is not None else "upstream_not_checked"
            records.append({"path":path,**info,"tree_status":status})
        for path in sorted(deps):
            info=actual[path]
            status=tree_check(tree,fold,sorted_paths,path,info) if tree is not None else "upstream_not_checked"
            if path in files:proof="included_in_selected_packages"
            elif status=="published_identical":proof="identical_in_trusted_tree"
            else:proof="unresolved_not_selected_or_published";unresolved+=1
            dep_records.append({"path":path,**info,"proof":proof})
        return {"schema_version":1,"local_hashes_match":True,"trusted_tree_checked":tree is not None,
                "trusted_tree_sha":tree_doc["sha"] if tree is not None else None,
                "dependency_resolution_complete":unresolved==0,"unresolved_dependencies":unresolved,
                "legacy_file_entries_missing_length":legacy,"duplicate_exact_entries":repeated,"total_unique_source_bytes":total,
                "manifests":manifest_meta,"files":records,"dependencies":dep_records,
                "verified_against_tree_and_dependencies":tree is not None and unresolved==0 and legacy==0,
                "publication_authorized":False}
    finally:os.close(fd)

if __name__=="__main__":
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument("--root",type=Path,required=True)
    a.add_argument("--manifest",action="append",required=True)
    a.add_argument("--trusted-tree",type=Path)
    a.add_argument("--allow-legacy-hash-only",action="store_true")
    x=a.parse_args()
    try:
        td=None
        if x.trusted_tree:
            with x.trusted_tree.open("rb") as f:raw=f.read(MAX_TREE+1)
            require(len(raw)<=MAX_TREE,"tree exceeds byte limit");td=json_data(raw)
        result=verify(x.root,x.manifest,td,x.allow_legacy_hash_only)
        print(json.dumps(result,indent=2))
        sys.exit(0 if result["verified_against_tree_and_dependencies"] else 3)
    except Reject as e:
        a.exit(2,"verification refused: "+str(e)+"\n")
    except (ValueError,OSError,KeyError,TypeError,RecursionError):
        a.exit(2,"verification refused: invalid or unavailable input\n")
