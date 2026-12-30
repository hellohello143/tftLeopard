import argparse,hashlib,json,sys,time
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.optimize import linear_sum_assignment
from damage import locate as damage,read_number
from tooltips import locate as panels
from evidence import strict_text,line_boxes
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'augment-tooltip-geometry'));from stars import locate as stars
def iou(a,b):
    n=max(0,min(a[2],b[2])-max(a[0],b[0]))*max(0,min(a[3],b[3])-max(a[1],b[1]));return n/max(1,(a[2]-a[0])*(a[3]-a[1])+(b[2]-b[0])*(b[3]-b[1])-n)
def containment(a,b):
    n=max(0,min(a[2],b[2])-max(a[0],b[0]))*max(0,min(a[3],b[3])-max(a[1],b[1]));return n/max(1,(b[2]-b[0])*(b[3]-b[1]))
def assignments(c,r):
    if not c or not r:return []
    a=np.array([[iou(x,y) for y in r] for x in c]);i,j=linear_sum_assignment((a>=.5)*(max(a.shape)+1+a),maximize=True);return [(int(u),int(v)) for u,v in zip(i,j) if a[u,v]>=.5]
sys.path.insert(0,str(P.parents[1]/'pretrained-ocr'));from probe import Reader
def csum(x):return hashlib.sha256(x.read_bytes()).hexdigest()
def verify():
    d=json.loads((P/'private/freeze.json').read_text())
    for file,sha in d['code_sha256'].items():assert csum(P/file)==sha
def go(ref,A,sha):
    verify();assert csum(ref)==sha;d=json.loads(ref.read_text());reader=Reader();res={};dc=0;wrong_damage_counts=[];perf={'damage':[],'panel':[]}
    for row in d['rows']:
        f=A/row['source_file'];assert csum(f)==row['source_sha256']
        for n in range(6):
            t=time.perf_counter()
            with Image.open(f) as im:ds=damage(im)
            if n:perf['damage'].append((time.perf_counter()-t)*1000)
            t=time.perf_counter()
            with Image.open(f) as im:ps=panels(im)
            if n:perf['panel'].append((time.perf_counter()-t)*1000)
        if 'damage_panel' in row:
            gt=row['damage_panel'];r=gt['rows'];ref1=[[x['portrait_xyxy'][0],min(x['portrait_xyxy'][1],x['value_xyxy'][1]),gt['outer_xyxy'][2],x['portrait_xyxy'][3]] for x in r];a={'refs':len(r),'proposals':len(ds),'by_reviewer':{},'number_exact':0,'number_wrong_candidate':0,'number_withheld':0,'number_attempted':0}
            for rn,rs in [('root',ref1),('luna',gt['luna_row_outer_xyxy'])]:
                mm=assignments([v['row_bbox_xyxy'] for v in ds],rs);a['by_reviewer'][rn]=dict(matches=len(mm),value_region_contains80=sum(containment(ds[u]['number_bbox_candidate'],r[j]['value_xyxy'])>=.8 for u,j in mm),portrait_region_contains80=sum(containment(ds[u]['portrait_bbox_candidate'],r[j]['portrait_xyxy'])>=.8 for u,j in mm))
                for u,j in mm:
                    with Image.open(f) as im:val=read_number(im,ds[u]['number_bbox_candidate'],reader)
                    z=a['by_reviewer'][rn];z['number_attempted']=z.get('number_attempted',0)+1;key='number_withheld' if val is None else 'number_exact' if val==r[j]['value'] else 'number_wrong_candidate';z[key]=z.get(key,0)+1
            res['damage']=a
        else:wrong_damage_counts.append(len(ds))
        if 'trait_tooltip' in row:
            g=row['trait_tooltip'];a={'refs':1,'proposals':len(ps),'by_reviewer':{},'title_exact':0,'title_wrong_candidate':0,'title_abstained':0,'body_line_candidate_count':0,'body_line_transcribed_candidates':0,'threshold_pairs_exact_text':0,'stat_percent_fields_exact_text':0,'canonical_state':None}
            for rn,pre in [('root',''),('luna','luna_')]:
                mm=assignments([v['panel_bbox_xyxy'] for v in ps],[g[pre+'outer_xyxy']]);b={'matched':bool(mm)}
                if mm:
                    p=ps[mm[0][0]];b.update(iou=round(iou(p['panel_bbox_xyxy'],g[pre+'outer_xyxy']),3),title_contains80=containment(p['title_bbox_candidate'],g[pre+'title_xyxy'])>=.8)
                    if pre+'icon_xyxy' in g:b['icon_contains80']=containment(p['icon_bbox_candidate'],g[pre+'icon_xyxy'])>=.8
                    if rn=='root':
                        with Image.open(f) as im:
                            text=strict_text(im.crop(p['title_bbox_candidate']),reader);lines=line_boxes(im,p['body_text_region']);textlines=[strict_text(im.crop(q),reader) for q in lines[:16]]
                        a['title_exact']=int(text is not None and text.casefold()==g['title'].casefold());a['title_wrong_candidate']=int(text is not None and not a['title_exact']);a['title_abstained']=int(text is None);a['body_line_candidate_count']=len(lines);a['body_line_transcribed_candidates']=sum(x is not None for x in textlines)
                        # Conservative exact threshold/stat fields need semantics, not just matching digits.
                        import re
                        for level,val in g['thresholds']:
                            if any(x and re.search(rf'\b{level}\b.*\b{val}\b.*decibel',x,re.I) for x in textlines):a['threshold_pairs_exact_text']+=1
                        for key,pat in [('health_percent','health'),('attack_damage_percent','attack damage'),('ability_power_percent','ability power'),('gold_chance_on_kill_percent','gold')]:
                            val=g[key]
                            if any(x and re.search(rf'\b{val}\s*%.*{pat}|{pat}.*\b{val}\s*%',x,re.I) for x in textlines):a['stat_percent_fields_exact_text']+=1
                a['by_reviewer'][rn]=b
            res['trait_tooltip']=a
        if 'rank_marker_examples' in row:
            a={'reviewed_angular_regions':len(row['rank_marker_examples']),'star_shape_candidates_in_reviewed_regions':0,'regions_with_star_shape_candidate':0,'numeric_star_ground_truth':None,'numeric_star_predictions':None}
            with Image.open(f) as im:
                for q in row['rank_marker_examples']:
                    ss=stars(im.crop(q['bbox_xyxy']),verified_rank_region=True);a['star_shape_candidates_in_reviewed_regions']+=len(ss);a['regions_with_star_shape_candidate']+=bool(ss)
            res['marker_appearance']=a
    return dict(scope='Three newly acquired source previews. Damage row outer geometry IoU>=.5 against both raters, numeric/name text conditional on matched region; portrait class never inferred. Trait semantic text must contain exact numbers and named concept. Rank-shape testing uses supplied reviewed regions only; no star count/owner inferred. Geometry wall-clock decode includes all scene negatives. No private reference rows.',results=res,non_damage_control_proposals=wrong_damage_counts,decode_geometry_timings={k:[round(float(z),1) for z in np.percentile(v,[50,95])] for k,v in perf.items()})
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('reference',type=Path);p.add_argument('source_dir',type=Path);p.add_argument('--sha256',required=True);a=p.parse_args();print(json.dumps(go(a.reference,a.source_dir,a.sha256),indent=2))
