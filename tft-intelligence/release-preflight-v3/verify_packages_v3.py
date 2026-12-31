"""v3 narrowly supports individually reviewed, public-only DEPENDENCIES.lock files."""
import argparse
import json
import os
from pathlib import Path, PurePosixPath
import re
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"release-preflight-v2"))
from verify_packages_v2 import (MAX_FILES,MAX_FILE,MAX_TOTAL,MAX_TREE,ROOTS,CAPABILITY_REGISTRY,
    Reject,require,hexstr,json_data,public_path,safe_open,hashes,merge,text_source,
    registry_dependencies,trusted_tree,tree_check,read_manifests,lock_reference,parse_lock)
LOCK_NAMES={"PROTOCOL.lock","DEPENDENCIES.lock"}

def parse_dependencies_lock(path,raw):
    require(PurePosixPath(path).name=="DEPENDENCIES.lock" and len(raw)<=16384,"unsupported dependency lock")
    try:s=raw.decode("ascii")
    except UnicodeError:raise Reject("non-ASCII dependency lock") from None
    require(s.endswith("\n"),"dependency lock must have final LF")
    lines=s[:-1].split("\n")
    require(1<=len(lines)<=64,"invalid dependency lock record count")
    public={};fold=set()
    for line in lines:
        m=re.fullmatch(r"([a-f0-9]{64})  ([A-Za-z0-9_./-]+)",line)
        require(m is not None,"invalid dependency lock record")
        h,ref=m.groups()
        require("private" not in {x.casefold() for x in ref.split("/")},"private dependency reference forbidden")
        target,is_private=lock_reference(path,ref)
        require(not is_private,"protected dependency reference forbidden")
        # Deliberately narrow to Python source and requirements text, not arbitrary
        # notes, manifests, bundled runtime binaries or any private protocol ledger.
        name=PurePosixPath(target).name
        require(PurePosixPath(target).suffix==".py" or re.fullmatch(r"requirements(?:-[A-Za-z0-9_-]+)?\.txt",name) is not None,
                "dependency lock allows only public Python and requirements text")
        require(target.casefold() not in fold,"duplicate dependency lock reference")
        fold.add(target.casefold())
        public[target]={"sha256":h}
    return public

def verify(root,manifests,tree_doc=None,allow_legacy=False,reviewed_locks=None):
    fd=os.open(root,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:
        files,deps,manifest_meta,repeated,legacy,fonts=read_manifests(fd,manifests,allow_legacy)
        reviewed_locks=reviewed_locks or {}
        require(type(reviewed_locks)is dict and len(reviewed_locks)<=32 and all(public_path(p)==p and PurePosixPath(p).name in LOCK_NAMES and hexstr(h,64) for p,h in reviewed_locks.items()),"invalid reviewed lock pin")
        require(set(reviewed_locks)=={p for p in files if p.endswith(".lock")},"every selected recognized lock needs its own exact reviewed SHA pin")
        seen_locks=[];dependency_locks=[];protected_refs=0
        tree,fold,sorted_paths=trusted_tree(tree_doc) if tree_doc is not None else (None,None,None)
        actual={};total=0
        def read(path,expected):
            nonlocal total,protected_refs
            doc=None
            if path.endswith(".lock"):require(path in files and path in reviewed_locks,"unreviewed protocol lock dependency")
            if path not in actual:
                require(len(actual)<MAX_FILES and total<MAX_TOTAL,"combined file/byte limit")
                raw=safe_open(fd,path,min(MAX_FILE,MAX_TOTAL-total));total+=len(raw)
                doc=text_source(path,raw)
                actual[path]=hashes(raw)
                if path.endswith(".lock"):
                    require(path in files and path in reviewed_locks and actual[path]["sha256"]==reviewed_locks[path], "protocol lock digest not individually reviewed")
                    if PurePosixPath(path).name=="DEPENDENCIES.lock":
                        lockdeps=parse_dependencies_lock(path,raw)
                        dependency_locks.append({"path":path,"sha256":actual[path]["sha256"],"public_source_pins":len(lockdeps)})
                    else:
                        lockdeps,n_private=parse_lock(path,raw)
                        seen_locks.append({"path":path,"sha256":actual[path]["sha256"],"public_source_pins":len(lockdeps),"protected_ledger_pins_not_checked":n_private})
                        protected_refs+=n_private
                    for dep,pin_meta in lockdeps.items():merge(deps,dep,pin_meta)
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
        return {"schema_version":3,"local_hashes_match":True,"trusted_tree_checked":tree is not None,
                "trusted_tree_sha":tree_doc["sha"] if tree is not None else None,
                "dependency_resolution_complete":unresolved==0,"unresolved_dependencies":unresolved,
                "legacy_file_entries_missing_length":legacy,"duplicate_exact_entries":repeated,"total_unique_source_bytes":total,
                "manifests":manifest_meta,"files":records,"dependencies":dep_records,
                "verified_against_tree_and_dependencies":tree is not None and unresolved==0 and legacy==0,
                "publication_authorized":False,
                "dependency_locks":dependency_locks,"protocol_locks":seen_locks,"protected_ledger_pins_not_checked":protected_refs,
                "external_runtime_fonts":[{"name":name,"declared_sha256":h,"status":"not_checked"} for name,h in sorted(fonts.values())],
                "runtime_prerequisites_verified":False}
    finally:os.close(fd)

if __name__=="__main__":
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument("--root",type=Path,required=True)
    a.add_argument("--manifest",action="append",required=True)
    a.add_argument("--trusted-tree",type=Path)
    a.add_argument("--allow-legacy-hash-only",action="store_true")
    a.add_argument("--reviewed-lock",action="append",default=[],help="exact repo-relative PROTOCOL.lock or DEPENDENCIES.lock path=SHA256 after individual content review")
    x=a.parse_args()
    try:
        td=None
        if x.trusted_tree:
            with x.trusted_tree.open("rb") as f:raw=f.read(MAX_TREE+1)
            require(len(raw)<=MAX_TREE,"tree exceeds byte limit");td=json_data(raw)
        approvals={}
        for spec in x.reviewed_lock:
            require(spec.count("=")==1,"invalid reviewed lock syntax")
            p,h=spec.split("=")
            require(p not in approvals,"duplicate reviewed lock pin")
            approvals[p]=h
        result=verify(x.root,x.manifest,td,x.allow_legacy_hash_only,approvals)
        print(json.dumps(result,indent=2))
        sys.exit(0 if result["verified_against_tree_and_dependencies"] else 3)
    except Reject as e:
        a.exit(2,"verification refused: "+str(e)+"\n")
    except (ValueError,OSError,KeyError,TypeError,RecursionError):
        a.exit(2,"verification refused: invalid or unavailable input\n")
