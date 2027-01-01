#!/usr/bin/env python3
"""Optional adapter for the actual published OmniGame-Bench TFT questions. No media download."""
import argparse, collections, hashlib, io, json, random, sys
from pathlib import Path
from urllib.request import urlopen
HERE=Path(__file__).resolve().parent
REV="ee7e9f8d71fc644e143d27c01da38dd4d110d08e"
URL="https://huggingface.co/datasets/ZhaokunYan/OmniGame-Bench/resolve/"+REV+"/data/questions.parquet"
EXPECTED="05cf2f135db35dda621a0a85494aa8695c80a2432317c327b5fdd28b0067860f"
def dataset(local,keys):
    import pyarrow.parquet as pq
    if local: buf=Path(local).read_bytes()
    else:
        with urlopen(URL,timeout=60) as r:buf=r.read(1_000_001)
    if hashlib.sha256(buf).hexdigest()!=EXPECTED:raise ValueError("wrong evaluation table checksum; use the pinned revision")
    tbl=pq.read_table(io.BytesIO(buf),columns=["game_name","question_id","video_id","dimension"]+keys)
    out=[r for r in tbl.to_pylist() if r["game_name"]=="Teamfight Tactics"]
    if len(out)!=500 or len({r["question_id"] for r in out})!=500:raise ValueError("unexpected external benchmark shape")
    return out
def refs():
    p=HERE/"reference"/"omni_tft_video_index.jsonl"
    index={}
    with p.open() as f:
        for line in f:
            r=json.loads(line)
            key=r["external_video_id"]
            if key in index:
                raise ValueError("duplicate external video reference")
            index[key]=r
    return index
def score(rows,submissions,ref):
    ids={r["question_id"] for r in rows};seen={};stats=collections.defaultdict(lambda:[0,0,0]);groups=collections.defaultdict(lambda:[0,0])
    for s in submissions:
        if not isinstance(s,dict) or set(s)!={"question_ref","choice"} or s["question_ref"] not in ids or s["question_ref"] in seen or s["choice"] not in ["A","B","C","D",None]:raise ValueError("each unique question_ref must exist; choice A-D or null; no extra fields")
        seen[s["question_ref"]]=s["choice"]
    for r in rows:
        pred=seen.get(r["question_id"]);correct=int(pred is not None and pred==r["answer"])
        stat=stats[r["dimension"]];stat[0]+=1;stat[1]+=int(pred is not None);stat[2]+=correct
        g=ref[r["video_id"]]["parent_family_key"]; groups[g][0]+=1;groups[g][1]+=correct
    def metrics(a):
        total,attempted,correct=a
        return {"support":total,"attempted":attempted,"correct":correct,"coverage":attempted/total,"accuracy_all":correct/total,"accuracy_given_attempt":correct/attempted if attempted else None}
    result=metrics([sum(a[j] for a in stats.values()) for j in range(3)])
    glist=[groups[g] for g in sorted(groups)];rng=random.Random(8181);boots=[]
    for _ in range(1000):
        sel=rng.choices(glist,k=len(glist));boots.append(sum(a[1] for a in sel)/sum(a[0] for a in sel))
    boots.sort()
    return {"benchmark":"OmniGame-Bench TFT external evaluation","revision":REV,"score_rule":"all expected questions; abstention and missing count as incorrect; coverage reported separately","overall":result,"by_dimension":{k:metrics(v) for k,v in sorted(stats.items())},"reference_parent_upload_groups":len(groups),"cluster_percentile_95_interval_accuracy":[boots[24],boots[974]],"cluster_interval_note":"1000 resamples with replacement of observed parent-upload families, seed 8181. This does not correct selection bias or detect cross-upload copies.","reference_video_count":len({r["video_id"] for r in rows})}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--parquet",help="private local checksum-matched copy; otherwise fetch public non-media table")
    s=p.add_subparsers(dest="mode",required=True);s.add_parser("questions",help="optional external eval prompts and options; no answers or evidence, no media")
    x=s.add_parser("score");x.add_argument("predictions",help="JSONL {question_ref,choice}, A-D or null; missing counted wrong")
    a=p.parse_args();ref=refs()
    if a.mode=="questions":
        for r in dataset(a.parquet,["question","options"]):
            print(json.dumps({"question_ref":r["question_id"],"video_ref":r["video_id"],"task":r["dimension"],"question":r["question"],"options":r["options"],"scope":"external_test_only","source":"OmniGame-Bench CC BY 4.0; see README; not a license for underlying videos"},ensure_ascii=False))
    else:
        with Path(a.predictions).open() as f:pred=[json.loads(line) for line in f if line.strip()]
        print(json.dumps(score(dataset(a.parquet,["answer"]),pred,ref),indent=2))
if __name__=="__main__":
    try: main()
    except (ValueError,OSError,KeyError,TypeError) as e: sys.exit(str(e))
