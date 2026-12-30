"""Deterministic source-local record builders; no media bytes included."""
from __future__ import annotations
import hashlib,json
from pathlib import Path
from still_contract import TABLES,VERSION,norm,canon,validate,require

def ident(prefix,*parts):return prefix+"_"+hashlib.sha256(canon(list(parts)).encode()).hexdigest()[:24]
def file_sha(p):
    h=hashlib.sha256()
    with Path(p).open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""):h.update(b)
    return h.hexdigest()
class Builder:
    def __init__(self,private=False,label="source-local still evidence"):
        self.private=private;self.cls="real" if private else "synthetic"
        scope="private_diagnostic_only" if private else "generated_fixture_only"
        self.d={"schema_version":VERSION,"release_id":ident("release",scope,label),"description":label,"scope":scope,**{t:[] for t in TABLES}}
        self.idx={t:{} for t in TABLES};self.by_sha={}
    def add(self,t,row):
        other=self.idx[t].get(row["id"])
        if other is not None:
            require(other==row,"duplicate ID with differing row");return row["id"]
        self.idx[t][row["id"]]=row;self.d[t].append(row);return row["id"]
    def source(self,sha,locator,kind="image",verified=False):
        sid=ident("src",sha);existing=self.idx["sources"].get(sid)
        if existing:
            require(existing["sha256"]==sha and existing["kind"]==kind,"source digest collision/kind conflict");return sid
        self.add("sources",{"id":sid,"kind":kind,"locator":locator,"sha256":sha,"rights":"metadata_only" if self.private else "own",
                            "rights_note":"Existing local diagnostic records only; no visual training or redistribution permission inferred." if self.private else "Generated original fixture; sidecar export does not grant media/training scope.","dataset_class":self.cls})
        self.add("source_policy",{"id":ident("policy",sid),"source_id":sid,"scope":"private_diagnostic_metadata_only" if self.private else "generated_original",
            "hash_status":"verified_local_bytes" if verified else "recorded_not_rechecked" if self.private else "generated_verified",
            "training_allowed":False,"redistribute_allowed":False,"media_embedded":False,"note":"Source pointer and evidence metadata only; this release contains no source image bytes."})
        return sid
    def group(self,key,kind="source_family",partition="unsplit",creator_group=None,video_group=None):
        gid=ident("group",key)
        existing=self.idx["split_groups"].get(gid)
        if existing:
            require(existing["partition"]==partition,"conflicting group partition");return gid
        self.add("split_groups",{"id":gid,"partition":partition,"reason":"Source family only; no match identity or chronology. Private diagnostic partitions do not authorize training."})
        self.add("group_context",{"id":ident("groupctx",gid),"group_id":gid,"kind":kind,"group_key":key,"creator_group":creator_group,"video_group":video_group,"assertion":"Source metadata grouping; not an independent match identity."})
        return gid
    def evidence(self,still,kind,pointer,note,box=None,roi_sha=None,hash_basis=None):
        s=self.idx["stills"][still];basis=hash_basis or ("recorded_unspecified" if roi_sha else "not_available")
        row={"id":ident("ev",still,kind,pointer,note,box,roi_sha,basis),"still_id":still,"source_id":s["source_id"],"kind":kind,
             "bbox_xyxy_px":box,"bbox_norm":norm(box,s["width"],s["height"]) if box is not None else None,
             "roi_sha256":roi_sha,"hash_basis":basis,"pointer":pointer,"note":note}
        return self.add("evidence",row)
    def metadata(self,still,kind,ev):
        return self.add("metadata_links",{"id":ident("meta",still,kind,ev),"still_id":still,"evidence_id":ev,"kind":kind})
    def still(self,*,sha,locator,group_key,width,height,image_kind=None,viewport=None,publication=None,publication_status=None,
              capture_start=None,capture_end=None,capture_status="unknown",patch_id=None,patch_status="unknown",patch_note=None,
              view_role="unknown",view_status="unknown",view_box=None,group_kind="source_family",partition="unsplit",creator_group=None,video_group=None,verified=False,note="Source-local still, no timeline."):
        s_id=ident("still",sha);gid=self.group(group_key,group_kind,partition,creator_group,video_group);sid=self.source(sha,locator,"image" if self.private else "fixture",verified)
        if s_id in self.idx["stills"]:
            s=self.idx["stills"][s_id]
            require((s["width"],s["height"],s["group_id"])==(width,height,gid),"duplicate source dimensions or group conflict; resolve explicitly")
            return s_id
        pubstatus=publication_status or ("source_claim" if publication else "unknown" if self.private else "not_applicable")
        if not self.private:
            capture_status="not_applicable" if capture_status=="unknown" else capture_status
            patch_status="not_applicable" if patch_status=="unknown" else patch_status
        s={"id":s_id,"source_id":sid,"group_id":gid,"width":width,"height":height,"viewport_xyxy_px":viewport,
           "image_kind":image_kind or ("static_preview" if self.private else "generated_fixture"),"view_role":view_role,"view_status":view_status,
           "publication_date":publication,"publication_status":pubstatus,"capture_date_start":capture_start,"capture_date_end":capture_end,"capture_status":capture_status,
           "patch_id":patch_id,"patch_status":patch_status,"temporal_scope":"still_only","access":"retrospective","note":note}
        self.add("stills",s);self.by_sha[sha]=s_id
        for k,msg in (("source_group","Opaque source group; no same-game assertion."),("resolution",f"Recorded source raster {width}x{height}.")):
            ev=self.evidence(s_id,"source_context",locator,msg);self.metadata(s_id,k,ev)
        if viewport is not None:self.metadata(s_id,"viewport",self.evidence(s_id,"geometry_reference",locator,"Reviewed/recorded active viewport, exact source pixels.",viewport))
        if publication:self.metadata(s_id,"publication_date",self.evidence(s_id,"source_context",locator,"Publication date assertion only, not capture date: "+publication))
        elif pubstatus=="listing_recency_only":self.metadata(s_id,"publication_date",self.evidence(s_id,"source_context",locator,"Listing recency only; no exact publication or capture day."))
        if capture_start:self.metadata(s_id,"capture_date",self.evidence(s_id,"source_context",locator,"Capture date evidence: "+capture_start+" to "+str(capture_end)))
        if patch_status not in ("unknown","not_applicable"):self.metadata(s_id,"patch_context",self.evidence(s_id,"source_context",locator,patch_note or "Patch claim/reference only; exact capture not established."))
        if view_role!="unknown":
            kind="visible_pixels" if view_status=="verified_visible_context" else "source_context"
            self.metadata(s_id,"view_role",self.evidence(s_id,kind,locator,"View context: "+view_role,view_box))
        return s_id
    def subject(self,s,kind,label,parent=None):
        return self.add("subjects",{"id":ident("sub",s,kind,label),"still_id":s,"kind":kind,"parent_subject_id":parent,"local_label":label})
    def patch(self,set_id,game_version,queue="reference_only",locale="en-US"):
        return self.add("patches",{"id":ident("patch",set_id,game_version,queue,locale),"set_id":str(set_id),"game_version":str(game_version),"queue":queue,"locale":locale})
    def catalog(self,patch_id,sha,version,locator,entries):
        source=self.source(sha,locator,"catalog")
        cid=self.add("catalogs",{"id":ident("catalog",sha,version),"patch_id":patch_id,"source_id":source,"version":version,"manifest_sha256":sha,"metadata_only":True,"note":"Pinned reference metadata only; no image, artwork or gameplay identity proof."})
        out={}
        for row in entries:
            key=row["canonical_key"];kind=row["kind"]
            out[key]=self.add("catalog_entries",{"id":ident("entry",cid,kind,key),"catalog_id":cid,"kind":kind,"canonical_key":key,"display_name":row["display_name"]})
        return cid,out
    def run(self,tool,version,config_sha):
        return self.add("runs",{"id":ident("run",tool,version,config_sha),"tool":tool,"version":version,"config_sha256":config_sha})
    def claim(self,still,subject,field,origin,status,basis,*,value=None,entry=None,reviewer=None,run=None,note="Unadjudicated.",evidence=(),candidates=()):
        cid=ident("claim",still,subject,field,origin,status,basis,value,entry,reviewer,run,note,list(evidence),list(candidates))
        self.add("claims",{"id":cid,"still_id":still,"subject_id":subject,"field":field,"origin":origin,"status":status,"basis":basis,
                           "value":value,"catalog_entry_id":entry,"reviewer_key":reviewer,"run_id":run,"confidence":None,"access":"retrospective","note":note})
        for ev in evidence:self.add("claim_evidence",{"id":ident("link",cid,ev),"claim_id":cid,"evidence_id":ev})
        for i,c in enumerate(candidates,1):
            self.add("candidates",{"id":ident("cand",cid,i),"claim_id":cid,"rank":i,"value":c["value"],"catalog_entry_id":c.get("catalog_entry_id"),
                                   "score_kind":c.get("score_kind","rank_only"),"raw_score":c.get("raw_score"),"probability":None,"note":c.get("note","Unresolved candidate.")})
        return cid
    def relation(self,a,b,kind,note):
        return self.add("claim_relations",{"id":ident("rel",a,b,kind),"left_claim_id":a,"right_claim_id":b,"relation":kind,"reason":note})
    def finish(self):validate(self.d);return self.d
