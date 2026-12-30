"""Regenerate derived external held-out reference metadata; fetches NO video or audio."""
import csv, io, json, hashlib, re, math, sys
from pathlib import Path
from urllib.request import urlopen
from urllib.parse import urlsplit,parse_qs
from collections import defaultdict,Counter
from concurrent.futures import ThreadPoolExecutor
import pyarrow.parquet as pq

ROOT=Path(__file__).resolve().parent
REV="ee7e9f8d71fc644e143d27c01da38dd4d110d08e"
BASE=f"https://huggingface.co/datasets/ZhaokunYan/OmniGame-Bench/resolve/{REV}/"
FILES=("video_urls.json","videos/manifest.json","data/questions.parquet")
EXPECTED={'video_urls.json': '06129f8d7015404b04a04b2cec3b8f0ebdb75f28b593aa224222d88160722d53', 'videos/manifest.json': '3c16fc78e64bdede568e55180740424f84e258ae83d053e45701e475f0187eff', 'data/questions.parquet': '05cf2f135db35dda621a0a85494aa8695c80a2432317c327b5fdd28b0067860f'}
def read(name):
    if name not in FILES:raise ValueError("non-metadata file forbidden")
    with urlopen(BASE+name,timeout=65) as r:
        b=r.read(4_000_001)
    if len(b)>4_000_000:raise ValueError("unexpected metadata payload size")
    if hashlib.sha256(b).hexdigest()!=EXPECTED[name]:raise ValueError("source payload failed pinned checksum: "+name)
    return b
def write_jsonl(path,rows):
    with path.open("w") as f:
        for row in rows:f.write(json.dumps(row,sort_keys=True,ensure_ascii=False)+"\n")
def sclock(s):
    # Source displays integer-second clocks with occasional fractional seconds.
    bits=s.split(":")
    return sum(float(v)*60**i for i,v in enumerate(reversed(bits)))
def clock(raw,dur):
    pts=re.findall(r"(?<!\d)(?:\d{1,3}:)?\d{1,2}:\d{2}(?:\.\d+)?(?!\d)",raw)
    if len(pts) not in (1,2):return None,None,"unparsed"
    s=sclock(pts[0]);e=sclock(pts[-1])
    if s<0 or e<s or e>dur:return None,None,"out_of_range_or_reversed"
    return round(s*1000),round(e*1000),"parsed"
def main():
    with ThreadPoolExecutor(max_workers=3) as ex: blob=dict(zip(FILES,ex.map(read,FILES)))
    urls={r["video_id"]:r["url"] for r in json.loads(blob[FILES[0]]) if r["video_id"].startswith("game_auto_tft_")}
    media={Path(r["path"]).stem:r for r in json.loads(blob[FILES[1]])["files"] if Path(r["path"]).stem.startswith("game_auto_tft_")}
    q=pq.read_table(io.BytesIO(blob[FILES[2]]),columns=["question_id","video_id","dimension","game_name","video_duration","evidence","url"]).to_pylist()
    q=[x for x in q if x["game_name"]=="Teamfight Tactics"]
    by=defaultdict(list)
    for row in q:by[row["video_id"]].append(row)
    records=[];links=[];issues=Counter()
    assert set(by)==set(urls) and set(urls)<=set(media), (len(by),len(media),len(urls))
    for vid,r in sorted(media.items()):
        u=urls.get(vid);p=urlsplit(u or "");bv=re.search(r"/video/(BV[a-zA-Z0-9]+)",p.path)
        # Parent video groups multipart/re-encoded sources conservatively; not a proven match ID.
        fam=f"bilibili:{bv.group(1)}" if bv else ("url:"+hashlib.sha256(u.encode()).hexdigest()[:24] if u else None)
        questions=by.get(vid,[])
        dur=questions[0]["video_duration"] if questions else None
        for it in sorted(questions,key=lambda x:x["question_id"]):
            assert it["url"]==u and it["video_duration"]==dur
            ev=[]
            for e in it["evidence"]:
                t=e["timestamp"];s,f,status=clock(t,dur);issues[status]+=1
                ev.append({"source_display":t,"start_ms":s,"end_ms":f,"parse_status":status})
            links.append({"question_ref":it["question_id"],"external_video_id":vid,"dimension":it["dimension"],"evidence_display_clocks":ev,"clock_domain":"source annotation video clock; not aligned to match time","external_holdout":True})
        records.append({"external_video_id":vid,"collection":"OmniGame-Bench","collection_revision":REV,"watch_url":u,"parent_family_key":fam,"source_page":parse_qs(p.query).get("p",[None])[0],"upstream_file_sha256":r["sha256"],"upstream_media_bytes":r["bytes"],"source_reported_duration_s":dur,"source_question_refs":len(questions),"status":"external_eval_locator" if questions else "unannotated_archive_locator","scope":"metadata_only","media_rights":"not_cleared","media_fetched":False,"source_video_identity":"upstream archive reference; not independently viewed","patch":None,"match_id":None,"training_allowed_by_this_registry":False})
    assert len({r["question_ref"] for r in links})==len(links)==500
    assert len(records)==51 and len(by)==50
    p=ROOT/"reference";p.mkdir(exist_ok=True)
    write_jsonl(p/"omni_tft_video_index.jsonl",records);write_jsonl(p/"omni_tft_evidence_locators.jsonl",links)
    summary={"source":"https://huggingface.co/datasets/ZhaokunYan/OmniGame-Bench/tree/"+REV,"source_authors":"ZhaokunYan/OmniGame-Bench contributors","revision":REV,"checked_on":"2026-12-30","collection_license":"CC-BY-4.0 for dataset material licensor controls; source footage not independently cleared","metadata_payloads_sha256":{k:hashlib.sha256(v).hexdigest() for k,v in blob.items()},"video_manifest_entries":len(records),"watch_url_locators":len(urls),"with_annotations":len(by),"unannotated":len(records)-len(by),"distinct_parent_url_families":len({r["parent_family_key"] for r in records if r["parent_family_key"]}),"unique_source_hashes":len({r["upstream_file_sha256"] for r in records}),"annotated_source_hours":round(sum(r["source_reported_duration_s"] or 0 for r in records)/3600,3),"questions":len(links),"question_dimensions":dict(Counter(x["dimension"] for x in links)),"evidence_clock_status_counts":dict(issues),"media_bytes_downloaded":0,"local_match_rows":0,"modifications":"Filtered TFT metadata, retained source URI/id and upstream hashes; grouped multipart URLs, derived coarse millisecond locators from source timestamp strings, omitted questions, answers, event text and all video. Duration and clock labels are source claims. This is external bench metadata, not newly observed gameplay or independently audited ground truth."}
    (p/"omni_provenance.json").write_text(json.dumps(summary,indent=2)+"\n");print(json.dumps(summary))
if __name__=="__main__":main()
