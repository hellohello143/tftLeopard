import argparse,hashlib,json,time
from pathlib import Path
import numpy as np
from PIL import Image
from tooltips import locate,armory_icons
from evidence import strict_text,line_boxes
from extra_score import verify,assignments,containment,iou,Reader,stars
def go(ref,root,digest):
    verify();assert hashlib.sha256(ref.read_bytes()).hexdigest()==digest;reader=Reader();rows=json.loads(ref.read_text())['rows'];out={'tooltip_source_count':0,'tooltip_refs':0,'tooltip_candidates':0,'geometry_by_reviewer':{k:dict(matches=0,icon_contains80=0,title_contains80=0,owner_footer_contains80=0) for k in ['root','luna']},'title_attempted':0,'title_exact':0,'title_abstained':0,'title_wrong_candidate':0,'owner_printed_exact':0,'owner_printed_abstained':0,'owner_printed_wrong_candidate':0,'stats_percent_exact_line':0,'armory_manually_named_offers':0,'armory_icon_proposals':0,'armory_matched_icons_by_reviewer':{'root':0,'luna':0},'armory_named_texts_automatically_read':0,'star_region_oracle':[],'negative_source_tooltip_candidates':0};wall=[]
    for q in rows:
        p=root/q['source_dir']/q['source_file'];assert hashlib.sha256(p.read_bytes()).hexdigest()==q['source_sha256']
        for n in range(6):
            t=time.perf_counter()
            with Image.open(p) as im:ps=locate(im);cards=armory_icons(im)
            if n:wall.append(1000*(time.perf_counter()-t))
        if 'item_tooltip' in q:
            out['tooltip_source_count']+=1;out['tooltip_refs']+=1;out['tooltip_candidates']+=len(ps);g=q['item_tooltip']
            for rn,pre in [('root',''),('luna','luna_')]:
                pairs=assignments([v['panel_bbox_xyxy'] for v in ps],[g[pre+'outer_xyxy']]);v=out['geometry_by_reviewer'][rn];v['matches']+=len(pairs)
                for i,j in pairs:
                    pred=ps[i];v['icon_contains80']+=containment(pred['icon_bbox_candidate'],g[pre+'icon_xyxy'])>=.8;v['title_contains80']+=containment(pred['title_bbox_candidate'],g[pre+'title_xyxy'])>=.8
                    if pre+'owner_name_xyxy' in g:v['owner_footer_contains80']+=containment(pred['footer_text_region'],g[pre+'owner_name_xyxy'])>=.8
                    if rn=='root':
                        with Image.open(p) as im:
                            name=strict_text(im.crop(pred['title_bbox_candidate']),reader)
                            owner=strict_text(im.crop(pred['footer_text_region']),reader) if g.get('owner_footer_printed') else None
                            lines=[strict_text(im.crop(bb),reader) for bb in line_boxes(im,pred['body_text_region'])[:16]]
                        out['title_attempted']+=1;k='title_abstained' if name is None else 'title_exact' if name.casefold()==g['title'].casefold() else 'title_wrong_candidate';out[k]+=1
                        if g.get('owner_footer_printed'):
                            k='owner_printed_abstained' if owner is None else 'owner_printed_exact' if owner.casefold()==g['owner_footer_printed'].casefold() else 'owner_printed_wrong_candidate';out[k]+=1
                        out['stats_percent_exact_line']+=int(any(t and g['visible_stat_text'] in t for t in lines))
        else:out['negative_source_tooltip_candidates']+=len(ps)
        if 'offers' in q:
            r=q['offers'];out['armory_manually_named_offers']=len(r);out['armory_icon_proposals']=len(cards)
            for rn,pre in [('root',''),('luna','luna_')]:
                pairs=assignments([v['icon_bbox_candidate'] for v in cards],[z[pre+'icon_xyxy'] for z in r]);out['armory_matched_icons_by_reviewer'][rn]=len(pairs)
        if 'visible_gold_star_glyphs' in q:
            g=q['visible_gold_star_glyphs']
            with Image.open(p) as im:ss=stars(im.crop(g['bbox_xyxy']),verified_rank_region=True)
            out['star_region_oracle'].append(dict(scope='reviewer-cropped visual upgrade particles, not assigned rank or identity',reviewed_visible_star_glyphs=g['count'],shape_proposals=len(ss)))
        if 'selected_panel' in q:
            g=q['selected_panel']
            # Explicit prelocalized primitive diagnostic, not automatic panel finding or rank.
            with Image.open(p) as im:ss=stars(im.crop(g['star_pips_xyxy']),verified_rank_region=True)
            out['star_region_oracle'].append(dict(scope='reviewer-cropped detail-header star shapes only, not automatic panel/identity/rank association',reviewed_visible_star_glyphs=g['printed_star_pips'],shape_proposals=len(ss)))
    out['decode_plus_panel_armory_p50_p95_ms']=[round(float(z),1) for z in np.percentile(wall,[50,95])]
    return dict(scope='Three new static VOD previews same creator; two item tooltip images same visible item identity and distinct sources, one separately marked non-tooltip selected-panel scene. Two independent reviewers approximate source geometry. Frozen outer box matching IoU>=.5; title/icon containment >=80% and unadmitted OCR candidates conditional on matched outer. No inferred canonical item/holder selection or body link. Oracle star crops are NOT automatic extraction or rank assignments. Timing geometry only. No raw source rows.',results=out)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('reference',type=Path);p.add_argument('source_root',type=Path);p.add_argument('--sha256',required=True);v=p.parse_args();print(json.dumps(go(v.reference,v.source_root,v.sha256),indent=2))
