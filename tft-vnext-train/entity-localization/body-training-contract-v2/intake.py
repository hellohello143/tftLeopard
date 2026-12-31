"""Create unapproved, unreviewed source intake drafts from explicitly selected local stills."""
import argparse,json
from pathlib import Path
from contract import VERSION,PART,file_under,source_image,text
def draft(root,files,*,creator,recording,match,duplicate_family,partition,policy='creator_disjoint'):
 if partition not in PART or not all(text(x) for x in (creator,recording,match,duplicate_family)):raise ValueError('source grouping and intended partition must be explicit')
 if policy not in ('creator_disjoint','within_creator_match_disjoint'):raise ValueError('invalid split policy')
 rows=[];seen=set()
 for name in files:
    p=file_under(root,name);_,im,h=source_image(p)
    if h in seen:raise ValueError('duplicate exact source image in intake')
    seen.add(h);w,ht=im.size
    rows.append(dict(id='source-'+h[:24],file=str(p.relative_to(root.resolve())),sha256=h,frame_size=[w,ht],partition=partition,creator_group=creator,video_group=recording,match_group=match,duplicate_group=duplicate_family,rights=dict(basis='unreviewed',permission_reference='',training_allowed=False,redistribute_allowed=False,authorization_review_status='pending',authorization_reviewed_by='',authorization_scope_note=''),scene='unknown',coverage='partial_diagnostic',review_region=[0,0,w,ht],reviewers=[],review_status='unreviewed',verified_empty_actor_region=False,bodies=[],ignore_regions=[]))
 if not rows:raise ValueError('select local still files')
 return dict(version=VERSION,split_policy=policy,sources=rows)
def cli():
 p=argparse.ArgumentParser();p.add_argument('source_root',type=Path);p.add_argument('output',type=Path);p.add_argument('files',nargs='+');p.add_argument('--creator',required=True);p.add_argument('--recording',required=True);p.add_argument('--match',required=True);p.add_argument('--duplicate-family',required=True);p.add_argument('--partition',required=True,choices=sorted(PART));p.add_argument('--policy',choices=['creator_disjoint','within_creator_match_disjoint'],default='creator_disjoint');a=p.parse_args()
 q=draft(a.source_root,a.files,creator=a.creator,recording=a.recording,match=a.match,duplicate_family=a.duplicate_family,partition=a.partition,policy=a.policy)
 with a.output.open('x') as f:json.dump(q,f,indent=2,allow_nan=False);f.write('\n')
 print(json.dumps(dict(draft_sources=len(q['sources']),training_admitted=0,review_pending=True)))
if __name__=='__main__':cli()
