"""Four correlated old gold-absent controls at real source raster size."""
from eval_stage_crosscheck import D,S,sha
from eval_lowres_dev import down
from lowres_source_predictor import configure,FIELDS
from PIL import Image
import collections,json

def main():
    fn=configure();rows=json.loads((D/'highres-live-consensus-reference.json').read_text())['rows'];pos=[r for r in rows if r['partition']=='development' and r['field']==FIELDS[2] and r['status']=='agreed_readable'];assert len(pos)==2
    stats=collections.defaultdict(collections.Counter)
    for r in pos:
        p=S/r['local_name'];assert sha(p)==r['source_sha256'];im=Image.open(p).convert('RGB');x,y,X,Y=r['rater1_tight_roi_xyxy'];pad=(x-2,y-2,X+3,Y+2)
        a=im.copy();a.paste(im.crop((X+3,y-2,X+6,Y+2)).resize((pad[2]-pad[0],pad[3]-pad[1])),pad[:2]);b=im.copy();area=(x-25,y-3,X+12,Y+4);b.paste(im.crop((area[0]+86,area[1],area[2]+86,area[3])),area[:2]);
        for n,img in [('gold_erased',a),('nearby_ui_substituted',b)]:
            for mode in (False,True):
                out=fn(down(img,mode));c=stats[n+'/'+('jpeg73' if mode else 'downsampled')];c['panel_eligible']+=int(out['panel_eligible']);c['withheld' if out['fields'][FIELDS[2]]['value'] is None else 'false_candidate']+=1
    print(json.dumps({'scope':'Two known development screens, two edits each and two correlated low-resolution encodings. Not independent hidden gameplay.','counts':{k:dict(v) for k,v in stats.items()}},indent=2))
if __name__=='__main__':main()
