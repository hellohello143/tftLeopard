"""Conservative deterministic sampling queue from an authorized COCO validation report.
This prepares human review, never training assignments. No pixel fetch/processing.
"""
from collections import Counter,defaultdict
import argparse,hashlib,json
from pathlib import Path
def plan(report,limit=60,group_cap=3):
    meta=report['metadata']
    imgs=[x for x in report['images'] if x.get('verified_image')]
    byimg=defaultdict(set);freq=Counter()
    for b in report['boxes']:
        key=b['source_image_record_id'];cat=str(b['source_category_name'])
        byimg[key].add(cat)
    for cats in byimg.values():freq.update(cats)
    # Conservative unknown session group: one source version until evidence shows different captures.
    def group(i):
        return i.get('creator_session_id') or i.get('match_id') or i.get('source_media_group_id') or f"UNRESOLVED_SOURCE:{meta['source_id']}:{meta['source_version']}"
    # Exact content duplicate groups excluded before ranked queue; preserve split conflicts for remediation.
    counts=Counter(i['sha256'] for i in imgs)
    candidates=[];seen=set()
    for i in sorted(imgs,key=lambda q:(q['sha256'],q['record_id'])):
        if i['sha256'] in seen:continue
        seen.add(i['sha256'])
        cats=byimg[i['record_id']]
        # Spread across distinct capture groups, prioritize rare visible annotations and high-native-resolution sources.
        novelty=sum(1/max(1,freq[c]) for c in cats)
        native=min(i['width'],i['height'])>=720
        reason=[]
        if counts[i['sha256']]>1:reason.append('exact_duplicate_group_review')
        if any(freq[c]<=3 for c in cats):reason.append('rare_annotation_class_review')
        if native:reason.append('native_720p_or_higher_candidate')
        if not i.get('game_patch'):reason.append('patch_evidence_needed')
        if not i.get('match_id'):reason.append('match/session_group_needed')
        if not i.get('rights_verified'):reason.append('rights_clearance_needed')
        reason.append('annotation_completeness_and_source_semantics_review')
        candidates.append((i,group(i),cats,novelty,native,reason))
    done=[];gcounts=Counter();covered=set()
    while len(done)<limit:
        eligible=[r for r in candidates if gcounts[r[1]]<group_cap]
        if not eligible:break
        # Novel classes and a new group are more valuable than another adjacent frame.
        i,g,cats,n,native,reason=max(eligible,key=lambda r:(gcounts[r[1]]==0,len(r[2]-covered),r[3],r[4],r[0]['sha256']))
        candidates=[r for r in candidates if r[0]['record_id']!=i['record_id']]
        gcounts[g]+=1;covered.update(cats)
        done.append(dict(review_task_id=hashlib.sha256((i['sha256']+meta['source_id']).encode()).hexdigest()[:24],source_image_record_id=i['record_id'],sha256=i['sha256'],source_split=i['source_split'],group_key=g,source_label_hints=sorted(cats),resolution=[i['width'],i['height']],reasons=reason,review_scope='human_triage_only',production_eligible=False,training_eligible=False))
    return {'candidate_unique_images':len(seen),'review_tasks':done,'remaining_unique_unselected':len(candidates),'group_cap':group_cap,'scope':'manual review plans only; group by verified creator/session/match and rights, never force split assignment'}
def main():
    ap=argparse.ArgumentParser();ap.add_argument('coco_report',type=Path);ap.add_argument('--limit',type=int,default=60);ap.add_argument('--group-cap',type=int,default=3);ap.add_argument('--output',type=Path,required=True)
    a=ap.parse_args();a.output.write_text(json.dumps(plan(json.loads(a.coco_report.read_text()),a.limit,a.group_cap),indent=2)+'\n')
if __name__=='__main__':main()
