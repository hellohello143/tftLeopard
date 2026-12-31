"""Additive single-pass body intake for the existing v2 trainer; no model or inference change.

The v2 per-source admission logic is intentionally frozen here; a structural regression
test compares its Python AST against the pinned reference except for the near-index.
"""
import argparse
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'supervised-body-detector-v2'))
from prepare import PARTS, read_json, dump, sha
from contract import (VERSION, RIGHTS, PART, require, text, file_under, source_image,
                      compact_hash, box, contains, intersects)

class NearIndex:
    """Exact radius-3 cross-partition search over 64-bit fingerprints.

    Four disjoint 16-bit blocks: at distance <=3 at least one block is identical.
    A bucket match alone is never grounds to reject a source.
    """
    def __init__(self):
        self.partitions = {}
        self.distance_checks = 0

    @staticmethod
    def keys(h):
        return tuple((shift, (h >> shift) & 0xffff) for shift in (0, 16, 32, 48))

    def cross_match(self, h, part):
        keys = self.keys(h)
        for other, buckets in self.partitions.items():
            if other == part:
                continue
            seen = set()
            for key in keys:
                for prior in buckets.get(key, ()):
                    if prior not in seen:
                        self.distance_checks += 1
                        if (prior ^ h).bit_count() <= 3:
                            return True
                        seen.add(prior)
        return False

    def add(self, h, part):
        buckets = self.partitions.setdefault(part, {})
        for key in self.keys(h):
            buckets.setdefault(key, set()).add(h)

def validate(doc,root):
 require(type(doc) is dict and doc.get('version')==VERSION,'version mismatch')
 policy=doc.get('split_policy','creator_disjoint');require(policy in ('creator_disjoint','within_creator_match_disjoint'),'invalid split policy')
 rows=doc.get('sources');require(type(rows) is list and rows,'no sources')
 ids=set();hashes=set();groups={k:{} for k in ['creator_group','video_group','match_group','duplicate_group']};index=NearIndex();counts={k:dict(frames=0,body=0,neutral=0,negative_frames=0,partial_diagnostic_frames=0,ignore=0) for k in sorted(PART)}
 for r in rows:
    ident=r.get('id');require(text(ident) and ident not in ids,'duplicate or missing source id');ids.add(ident)
    part=r.get('partition');require(part in PART,'invalid partition')
    rights=r.get('rights',{});require(type(rights) is dict,'rights malformed')
    if part!='diagnostic_only':
       require(rights.get('basis') in RIGHTS and rights.get('training_allowed') is True and text(rights.get('permission_reference')),'no explicit owner/license/generator training authorization')
       require(rights.get('diagnostic_only') is not True,'diagnostic source cannot train/validate/lock test')
       if rights.get('basis')!='generated_original':
          require(rights.get('authorization_review_status')=='explicitly_reviewed' and text(rights.get('authorization_reviewed_by')) and text(rights.get('authorization_scope_note')),'real source authorization requires an explicit reviewer and scope attestation')
    require(rights.get('redistribute_allowed') is False,'this local training contract does not authorize public media export')
    for k,seen in groups.items():
       g=r.get(k);require(text(g),f'{k} required (declare conservative family when uncertain)')
       if k=='creator_group' and policy=='within_creator_match_disjoint':continue
       if g in seen:
          require(seen[g]==part,'source/creator/video/match/duplicate group leakage across partitions')
       seen[g]=part
    path=file_under(root,r.get('file'));hsh=r.get('sha256');require(isinstance(hsh,str) and re.fullmatch('[0-9a-f]{64}',hsh),'missing source SHA')
    raw,im,computed=source_image(path,hsh)
    require(hsh not in hashes,'duplicate exact source image');hashes.add(hsh)
    w,h=im.size;require(r.get('frame_size')==[w,h],'source dimensions mismatch');ph=compact_hash(im)
    # Conservative screening, exact duplicate and declared groups are mandatory.
    # Near duplicates across partitions require manual regrouping rather than allowing a silent exception.
    require(not index.cross_match(ph,part),'near-duplicate source risk across partitions; regroup before training')
    index.add(ph,part)
    scene=r.get('scene');require(scene in ('gameplay','postgame','carousel','other'),'scene missing')
    coverage=r.get('coverage');require(coverage in ('exhaustive_visible','partial_diagnostic'),'coverage missing')
    if part!='diagnostic_only':require(coverage=='exhaustive_visible','partial labels cannot become training/test negatives')
    roi=r.get('review_region');require(box(roi,w,h),'review region invalid')
    reviewers=r.get('reviewers');require(type(reviewers) is list and len(reviewers)==len(set(reviewers)) and all(text(x) for x in reviewers) and len(reviewers)>=1,'reviewer identifiers required')
    if part in ('calibration','locked_test'):require(len(reviewers)>=2 and r.get('review_status')=='adjudicated','two independent reviewers and final adjudication required')
    else:require(r.get('review_status') in ('single_reviewed','adjudicated'),'review status required')
    bodies=r.get('bodies');ignores=r.get('ignore_regions')
    require(type(bodies) is list and type(ignores) is list,'body/ignore lists required')
    a=counts[part];a['frames']+=1;a['partial_diagnostic_frames']+=coverage=='partial_diagnostic'
    if coverage=='exhaustive_visible' and not bodies:
       require(r.get('verified_empty_actor_region') is True,'empty reviewed region requires explicit negative confirmation');a['negative_frames']+=1
    if bodies or coverage!='exhaustive_visible':require(r.get('verified_empty_actor_region') is False,'contradictory verified-empty assertion')
    if scene!='gameplay':require(not bodies,'non-gameplay screen is not a body-positive training image')
    for z in bodies:
       b=z.get('bbox_xyxy_px');require(box(b,w,h) and contains(roi,b),'body must be in reviewed source region')
       require(z.get('kind') in ('visible_actor','visible_neutral_actor'),'unsupported body category')
       require(z.get('visibility') in ('clear','partial_visible'),'visibility status required')
       require(z.get('zone_hint') in ('field','bench','unknown'),'source-local zone hint only')
       require(z.get('identity') is None and z.get('owner') is None and z.get('cell') is None,'no inferred identity/owner/cell in body contract')
       if z['kind']=='visible_neutral_actor':require(text(z.get('neutral_evidence_note')),'neutral requires source-supported distinct evidence')
       a['body']+=1;a['neutral']+=z['kind']=='visible_neutral_actor'
    for z in ignores:
       require(box(z.get('bbox_xyxy_px'),w,h) and contains(roi,z['bbox_xyxy_px']),'ignore region invalid')
       require(z.get('reason') in ('occluded','ambiguous_actor','overlay','unreviewable'),'ignore reason required')
       require(not any(intersects(z['bbox_xyxy_px'],v['bbox_xyxy_px']) for v in bodies),'resolved body must not overlap ignore region; split or adjudicate')
       a['ignore']+=1
 return counts
def prepare(manifest,root,out):
 doc,source_manifest_sha=read_json(manifest);counts=validate(doc,root)
 if not all(counts[k]['frames'] and counts[k]['body'] and counts[k]['negative_frames'] for k in PARTS):raise ValueError('each split needs reviewed visible bodies and genuine verified-empty negatives')
 supervised=[r for r in doc['sources'] if r['partition'] in PARTS]
 actual=[r for r in supervised if r['rights']['basis']!='generated_original']
 dataset_scope='generated_only' if not actual else 'authorized_real_evaluation'
 if actual:
    for part in ('calibration','locked_test'):
       if any(r['rights']['basis']=='generated_original' for r in supervised if r['partition']==part):raise ValueError('real evaluation splits require authorized real sources only')
    real_train=[r for r in actual if r['partition']=='train']
    if not any(r['bodies'] for r in real_train) or not any(r['verified_empty_actor_region'] for r in real_train):raise ValueError('real training split requires real body-positive and verified-empty sources')
 # TorchVision FasterRCNN losses do not honor arbitrary COCO ignore masks; fail closed.
 # Check all three splits before writing anything.
 for row in supervised:
    w,h=row['frame_size']
    if row['ignore_regions'] or row['review_region']!=[0,0,w,h]:
       raise ValueError('mask-aware loader required: unresolved/unchecked areas are not negatives')
 out.mkdir(parents=True,exist_ok=False);s={}
 for k in PARTS:
     subset=dict(version=VERSION,split_policy=doc.get('split_policy','creator_disjoint'),sources=[r for r in doc['sources'] if r['partition']==k])
     p=out/(k+'.json');dump(p,subset)
     g=sum(r['rights']['basis']=='generated_original' for r in subset['sources']);n=len(subset['sources'])
     s[k]=dict(sha256=sha(p),frames=counts[k]['frames'],bodies=counts[k]['body'],negative_frames=counts[k]['negative_frames'],generated_frames=g,authorized_real_frames=n-g)
 r=dict(version='tft-body-sealed-split/2.0',dataset_manifest_sha256=source_manifest_sha,dataset_scope=dataset_scope,split_policy=doc.get('split_policy','creator_disjoint'),splits=s,training_backend='torchvision_fasterrcnn_no_ignored_regions',note='Integrity seal, not a rights/license verification or cryptographic signer. Independent data steward retains locked split.')
 dump(out/'receipt.json',r);return r

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('manifest', type=Path)
    parser.add_argument('source_root', type=Path)
    parser.add_argument('out', type=Path)
    parser.add_argument('--allow-private-output', action='store_true')
    args = parser.parse_args()
    if not args.allow_private_output:
        parser.error('private split manifests require explicit opt-in')
    print(json.dumps(prepare(args.manifest, args.source_root, args.out), indent=2))
