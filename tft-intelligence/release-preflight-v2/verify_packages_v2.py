"""v2 source-only verifier. Public source checks only; external runtime pins are declarations."""
import argparse
import json
import os
from pathlib import Path, PurePosixPath
import re
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"release-preflight"))
from verify_packages import (MAX_FILES, MAX_FILE, MAX_TOTAL, MAX_TREE, MAX_MANIFEST, ROOTS,
    CAPABILITY_REGISTRY, Reject, require, hexstr, json_data, public_path, normalized,
    safe_open, hashes, pin, merge, dependency_path, text_source, registry_dependencies,
    trusted_tree, tree_check)

def lock_reference(lock_path,ref):
    require(type(ref)is str and 1<=len(ref)<=180 and re.fullmatch(r"[A-Za-z0-9_./-]+",ref) is not None,
            "invalid protocol reference syntax")
    parts=list(PurePosixPath(lock_path).parts[:-1])
    for x in ref.split("/"):
        require(x and x!="." and (x==".." or not x.startswith(".")), "invalid protocol reference component")
        if x=="..":
            require(len(parts)>1,"protocol reference escapes approved source root")
            parts.pop()
        else:parts.append(x)
    require(parts[0] in ROOTS and len(parts)>1,"invalid protocol reference root")
    path="/".join(parts)
    if "private" in parts:
        # The individually reviewed lock may contain hashes of private JSON ledgers.
        # Deliberately do not return this path/hash to the caller or open the reference.
        require(PurePosixPath(path).suffix==".json" and all(x not in {"secrets","credentials","media","images","weights"} for x in parts),
                "unsupported protected protocol reference")
        return path,True
    require(PurePosixPath(path).suffix in (".py",".md",".json",".c",".js",".css",".html",".txt"),
            "unsupported protocol source reference")
    return public_path(path),False

def parse_lock(path,raw):
    require(PurePosixPath(path).name=="PROTOCOL.lock" and len(raw)<=16384,"unsupported protocol lock")
    try:s=raw.decode("ascii")
    except UnicodeError:raise Reject("non-ASCII lock") from None
    lines=s.splitlines()
    require(1<=len(lines)<=64 and s.endswith("\n") and "\r" not in s,"invalid protocol lock record count")
    refs=set();folded=set();public={};private=0
    for line in lines:
        m=re.fullmatch(r"([a-f0-9]{64})  ([A-Za-z0-9_./-]+)",line)
        require(m is not None,"invalid protocol lock record")
        h,ref=m.groups();target,is_private=lock_reference(path,ref)
        require(target not in refs and target.casefold() not in folded,"duplicate protocol reference")
        refs.add(target);folded.add(target.casefold())
        if is_private:private+=1
        else:public[target]={"sha256":h}
    return public,private

def read_manifests(fd,paths,allow_legacy):
    files={};deps={};manifest_metas=[];repeated=0;legacy=0;fonts={}
    require(1<=len(paths)<=24 and len(set(paths))==len(paths),"duplicate or excessive manifest inputs")
    for path in paths:
        p=public_path(path)
        require(re.fullmatch(r"[A-Z0-9.-]*PUBLIC[A-Z0-9.-]*(FILES|ALLOWLIST)\.json",PurePosixPath(p).name) is not None,"not recognized public manifest name")
        raw=safe_open(fd,p,MAX_MANIFEST);doc=json_data(raw)
        require(type(doc)is dict and {"scope","files"}<=doc.keys() and not doc.keys()-{"scope","files","existing_dependency_pins","existing_parent_dependencies","existing_workspace_dependencies","font_sha256"},"unsupported manifest shape")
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
        workspace=doc.get("existing_workspace_dependencies",{})
        require(type(workspace)is dict and len(workspace)<=MAX_FILES,"invalid workspace dependency map")
        for r,h in workspace.items():
            require(hexstr(h,64),"invalid workspace dependency sha256")
            merge(deps,public_path(r),{"sha256":h})
        fonts_local=doc.get("font_sha256",{})
        require(type(fonts_local)is dict and len(fonts_local)<=64,"invalid external font pin map")
        for name,h in fonts_local.items():
            require(type(name)is str and re.fullmatch(r"[A-Za-z0-9_-][A-Za-z0-9_.-]{0,95}\.(?:ttf|ttc|otf)",name,re.I) is not None and hexstr(h,64),"invalid external font pin")
            folded=name.casefold()
            require(folded not in fonts or fonts[folded]==(name,h),"conflicting external font pin")
            fonts[folded]=(name,h)
        require(len(fonts)<=64,"too many external font pins")
        manifest_metas.append({"path":p,**hashes(raw)})
    return files,deps,manifest_metas,repeated,legacy,fonts

def verify(root,manifests,tree_doc=None,allow_legacy=False,reviewed_locks=None):
    fd=os.open(root,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:
        files,deps,manifest_meta,repeated,legacy,fonts=read_manifests(fd,manifests,allow_legacy)
        reviewed_locks=reviewed_locks or {}
        require(type(reviewed_locks)is dict and len(reviewed_locks)<=32 and all(public_path(p)==p and p.endswith("/PROTOCOL.lock") and hexstr(h,64) for p,h in reviewed_locks.items()),"invalid reviewed lock pin")
        require(set(reviewed_locks)=={p for p in files if p.endswith(".lock")},"every selected protocol lock needs its own exact reviewed SHA pin")
        seen_locks=[];protected_refs=0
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
                    lockdeps,n_private=parse_lock(path,raw)
                    for dep,pin_meta in lockdeps.items():merge(deps,dep,pin_meta)
                    seen_locks.append({"path":path,"sha256":actual[path]["sha256"],"public_source_pins":len(lockdeps),"protected_ledger_pins_not_checked":n_private})
                    protected_refs+=n_private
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
        return {"schema_version":2,"local_hashes_match":True,"trusted_tree_checked":tree is not None,
                "trusted_tree_sha":tree_doc["sha"] if tree is not None else None,
                "dependency_resolution_complete":unresolved==0,"unresolved_dependencies":unresolved,
                "legacy_file_entries_missing_length":legacy,"duplicate_exact_entries":repeated,"total_unique_source_bytes":total,
                "manifests":manifest_meta,"files":records,"dependencies":dep_records,
                "verified_against_tree_and_dependencies":tree is not None and unresolved==0 and legacy==0,
                "publication_authorized":False,
                "protocol_locks":seen_locks,"protected_ledger_pins_not_checked":protected_refs,
                "external_runtime_fonts":[{"name":name,"declared_sha256":h,"status":"not_checked"} for name,h in sorted(fonts.values())],
                "runtime_prerequisites_verified":False}
    finally:os.close(fd)

if __name__=="__main__":
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument("--root",type=Path,required=True)
    a.add_argument("--manifest",action="append",required=True)
    a.add_argument("--trusted-tree",type=Path)
    a.add_argument("--allow-legacy-hash-only",action="store_true")
    a.add_argument("--reviewed-lock",action="append",default=[],help="exact repo-relative PROTOCOL.lock path=SHA256 after individual content review")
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
