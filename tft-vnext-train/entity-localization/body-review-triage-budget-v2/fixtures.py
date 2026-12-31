"""Original generated non-game noise fixtures; mock permissions and person-minute estimates."""
import random
from pathlib import Path
from PIL import Image
from budget_triage import plan,SPLITS
from intake import draft
from contract import VERSION
def create(root):
    rows=[];hints=[];n=0
    for p,groups in [('train',6),('calibration',3),('locked_test',3)]:
        for i in range(groups):
            for j in range(4):
                rng=random.Random(8199+n);im=Image.new('RGB',(72,56));im.putdata([tuple(rng.randrange(256) for _ in range(3)) for __ in range(72*56)]);f=f'frame{n}.png';im.save(root/f)
                g=f'{p}-group-{i}'
                r=draft(root,[f],creator=g,recording=g,match=g,duplicate_family=g,partition=p)['sources'][0]
                # Exercise attested-real admission branch without any real imagery or actual permission claim.
                r['rights'].update(basis='explicit_training_license',training_allowed=True,authorization_review_status='explicitly_reviewed',authorization_reviewed_by='fictional fixture test',authorization_scope_note='generated fixture only',permission_reference='fixture only')
                obs=dict(source_id=r['id'],source_sha256=r['sha256'],kind='prelabel_observation_hint',estimated_minutes=[3,5,8,10][(j+i)%4],scene_hint='other' if j==0 else 'gameplay',empty_control_hint='candidate' if j==0 else 'unknown',crowding_hint=['unknown','sparse','moderate','crowded'][j],zone_hint=['unknown','field','bench','mixed'][j],scale_hint=['unknown','large','medium','small'][j])
                if p=='train':obs.update(model_disagreement='high' if j==3 else 'low',zero_prediction='yes' if j==2 else 'no',miss_suspicion='high' if j==2 else 'unknown')
                rows.append(r);hints.append(obs);n+=1
    return {'version':VERSION,'split_policy':'creator_disjoint','sources':rows},{'version':'tft-body-budget-triage-hints/2.0','rows':hints}
