"""Known earlier real-source hidden economy counterfactuals at 640 pixels."""
import collections,json
from PIL import Image
from eval_stage_crosscheck import D,S,sha
from eval_lowres_dev import down
import lowres_source_predictor as v2,lowres_source_v31 as v31
F=v2.FIELDS

def main():
    v31.configure();rows=json.loads((D/'highres-live-consensus-reference.json').read_text())['rows'];pos=[r for r in rows if r['partition']=='development' and r['field'] in F[1:] and r['status']=='agreed_readable'];assert len(pos)==4
    counts=collections.defaultdict(collections.Counter)
    for r in pos:
        p=S/r['local_name'];assert sha(p)==r['source_sha256'];im=Image.open(p).convert('RGB');x,y,X,Y=r['rater1_tight_roi_xyxy'];pad=(x-2,y-2,X+3,Y+2);base=im.copy();base.paste(im.crop((X+3,y-2,X+6,Y+2)).resize((pad[2]-pad[0],pad[3]-pad[1])),pad[:2]);edits=[('numeric_token_erased',base)]
        if r['field']==F[2]:
            area=(x-25,y-3,X+12,Y+4);z=im.copy();z.paste(im.crop((area[0]+86,area[1],area[2]+86,area[3])),area[:2]);edits.append(('neighbor_ui_substituted',z))
        else:
            area=(x-29,y-2,X+8,Y+3);z=im.copy();z.paste(im.crop((area[0],area[1]+19,area[2],area[3]+19)),area[:2]);edits.append(('xp_strip_substituted',z))
        for name,z in edits:
            for mode in (False,True):
                lo=down(z,mode)
                for k,fn in [('v2',v2.predict),('v31',v31.predict)]:
                    a=fn(lo);c=counts[k,r['field'],name,'jpeg73' if mode else 'downsampled'];c['shop_eligible']+=int(a['panel_eligible']);c['withheld' if a['fields'][r['field']]['value'] is None else 'false_candidate']+=1
    print(json.dumps({'scope':'Earlier two actual development screens, two edited negative controls per economy field and two low-resolution encodings; correlated, not natural hidden gameplay.','counts':{'/'.join(k):dict(v) for k,v in counts.items()}},indent=2))
if __name__=='__main__':main()
