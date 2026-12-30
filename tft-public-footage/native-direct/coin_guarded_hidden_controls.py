"""Frozen V3.4 negative controls; no model tuning. Aggregate-only output.

Natural hidden fields come from previously reviewed dev/staged sources.
Edited controls use the two known readable live development gold fields:
retain all other HUD pixels and either remove the digit group or replace
the whole gold area with another location on the same in-game UI strip.
Edited controls are not independent screenshots or natural scout screens.
"""
from pathlib import Path
import hashlib,json,collections
from PIL import Image
import coin_guarded_predictor as model
import direct_fast_predictor as old
P=Path(__file__).resolve().parent;W=P.parents[1];D=W/'tft-vnext-train/modern-hud-qa/private';S=W/'tft-vnext-train/modern-global-acquisition/private'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def run():
    assert sha(P/'coin_guarded_predictor.py')=='765cb0e348c0c75d83bbda2f8532ff5bb10d1e34b11cd30d16b2e43b6e15f59b'
    rows=json.loads((D/'highres-live-consensus-reference.json').read_text())['rows']
    pos=[r for r in rows if r['partition']=='development' and r['field']=='economy.gold' and r['status']=='agreed_readable'];assert len(pos)==2
    out=collections.defaultdict(collections.Counter)
    for r in pos:
        p=S/r['local_name'];assert sha(p)==r['source_sha256'];im=Image.open(p).convert('RGB')
        x,y,X,Y=r['rater1_tight_roi_xyxy'];pad=(x-2,y-2,X+3,Y+2)
        versions={}
        # Replace digits with a neighboring patch of the same dark plate; retain the real coin and adjacent streak.
        a=im.copy();a.paste(im.crop((X+3,y-2,X+6,Y+2)).resize((pad[2]-pad[0],pad[3]-pad[1])),pad[:2]);versions['numbers_removed_real_plate']=a
        # Substitute an in-game neighboring streak UI region (not true gold).
        area=(x-25,y-3,X+12,Y+4)
        a=im.copy();a.paste(im.crop((area[0]+86,area[1],area[2]+86,area[3])),area[:2]);versions['unrelated_neighbor_ui_in_gold_area']=a
        for name,img in versions.items():
            for key,fn in [('fast_v31',old.predict),('coin_v34',model.predict)]:
                z=fn(img);c=out[key+':'+name];v=z['fields']['economy.gold']['value']
                c['shop_still_eligible']+=int(z['panel_eligible']);c['withheld' if v is None else 'false_candidate']+=1
    return dict(scope='Two original real dev frames, two fabricated gold-hidden edits each. All other pixels retained, including real shop. Not four independent games; separate from natural hidden cohort. Do not infer a real-world false-positive rate.',results={k:dict(v) for k,v in out.items()})
if __name__=='__main__':print(json.dumps(run(),indent=2))
