#!/usr/bin/env python3
"""Convert extractor candidates to a validated, retrospective-only release. A candidate is not a verified game fact."""
import argparse, hashlib, json, math, sys
from fractions import Fraction
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'schema'))
from contract import VERSION,TABLES
from checks import validate

def require(ok,msg):
    if not ok:raise ValueError(msg)
def hid(*parts):
    return hashlib.sha256(json.dumps(parts,separators=(',',':')).encode()).hexdigest()[:24]
def filehash(path):
    h=hashlib.sha256()
    with open(path,'rb') as f:
        for buf in iter(lambda:f.read(1<<20),b''):h.update(buf)
    return h.hexdigest()
def build(rows,m,configdigest,inputdigest):
    d={k:[] for k in TABLES};d.update(schema_version=VERSION,release_id='vision_'+hid(configdigest,inputdigest),description='Retrospective sparse extraction results; known machine output is not verified TFT game truth.')
    req=['source_sha256','calibration_sha256','dataset_class','rights','rights_note','rights_reviewed','locator','canonical_game_key','patch','split_group','clock_definition','spans']
    require(all(x in m for x in req),'Missing reviewed source-to-game mapping')
    require(m['rights_reviewed'] is True and m['rights'] in ('own','permission','licensed'),'Source must be rights-cleared for this processing')
    require(m['dataset_class'] in ('synthetic','real'),'Invalid dataset class')
    require(m['spans'] and m['canonical_game_key'],'Empty source-to-game mapping')
    patch='patch_'+hid(m['patch']);gid='game_'+hid(m['canonical_game_key'],m['dataset_class']);sid='asset_'+m['source_sha256'][:24];group='group_'+hid(m['split_group']);rid='run_'+hid(configdigest,inputdigest)
    d['patches'].append({'id':patch,**m['patch']});d['sources'].append(dict(id=sid,kind='fixture' if m['dataset_class']=='synthetic' else 'vod',locator=m['locator'],sha256=m['source_sha256'],rights=m['rights'],rights_note=m['rights_note'],dataset_class=m['dataset_class']))
    d['split_groups'].append(dict(id=group,partition='unsplit',reason='Unsplit until source/game groups are deduplicated.'));d['games'].append(dict(id=gid,patch_id=patch,canonical_key=m['canonical_game_key'],group_id=group,dataset_class=m['dataset_class'],clock_definition=m['clock_definition']))
    extractor_version = None
    subject='entity_'+hid(gid,'screen');d['entities'].append(dict(id=subject,game_id=gid,kind='other',catalog_key=None,owner_id=None))
    spans={};povs={}
    for span in m['spans']:
        n=span['segment_id'];require(n not in spans,'Duplicate segment mapping')
        if span['alignment']!='confirmed':raise ValueError('Provide a confirmed temporal mapping; keep unmapped evidence in raw observations')
        seat=span.get('pov_seat');pov=None
        if seat is not None:
            pov='pov_'+hid(gid,seat)
            if seat not in povs:d['participants'].append(dict(id=pov,game_id=gid,seat=seat,role='player'));povs[seat]=pov
        s=dict(id='seg_'+hid(gid,sid,n),game_id=gid,source_id=sid,pov_id=pov,**{k:span[k] for k in ['src_start_ms','src_end_ms','game_start_ms','game_end_ms','alignment','view']})
        require(s['src_start_ms']<s['src_end_ms'] and s['game_start_ms']<s['game_end_ms'],'Bad span')
        d['segments'].append(s);spans[n]=s
    last=None
    for r in rows:
        if extractor_version is None:
            extractor_version = r["schema_version"]
            require(extractor_version in ("tft-vision/0.2.0", "tft-vision/0.3.0", "tft-vision/0.3.1"), "Unknown extractor version")
            d["runs"].append(dict(id=rid, tool="vision.py + normalize.py",
                                  version=extractor_version, config_sha256=configdigest))
        require(r["schema_version"] == extractor_version, "Mixed extractor versions")
        require(r['asset_sha256']==m['source_sha256'] and r['calibration_sha256']==m['calibration_sha256'],'Input does not match reviewed video/calibration digest')
        cls={'synthetic_fixture':'synthetic','authorized_gameplay':'real'}.get(r['source_class'])
        require(cls==m['dataset_class'],'Dataset partition conflict')
        t=r['elapsed_us'];require(last is None or t>last,'Nonmonotone frame time');last=t
        if not r['observations']:continue
        s=spans.get(r['segment_id']);require(s is not None,'Missing reviewed span for observed frame')
        # A mapping can intentionally withhold the role, but must not
        # contradict the explicit role of an observed calibration interval.
        view = r.get("view")
        if view in ("player", "broadcast", "postgame"):
            require(s["view"] in (view, "unknown"), "Observed/calibration view conflicts with reviewed span")
        # Segment source clock = elapsed from first displayed PTS. Preserve exact container PTS in pointers.
        t_ms=Fraction(t,1000);require(s['src_start_ms']<=t_ms<s['src_end_ms'],'Frame outside reviewed span')
        # One bucket contains the observed instant, not a persistent state interval.
        game=Fraction(s['game_start_ms'])+(t_ms-s['src_start_ms'])*Fraction(s['game_end_ms']-s['game_start_ms'],s['src_end_ms']-s['src_start_ms'])
        lo=math.floor(game);src=math.floor(t_ms);w,h=r['frame_size'];require(w>0 and h>0,'Bad frame size')
        for o in r['observations']:
            box=o['bbox_xyxy_px'];field=o['field'];token=hid(gid,sid,r['pts'],r['time_base'],field,rid);fid='f_'+token;eid='e_'+token
            pointer = {k: r[k] for k in ("pts", "time_base", "elapsed_us", "calibration_sha256")}
            pointer.update(bbox_xyxy_px=box, roi_rgb_sha256=o["roi_rgb_sha256"])
            if "search_window_xyxy_px" in o:
                pointer.update(search_window_xyxy_px=o["search_window_xyxy_px"],
                               search_rgb_sha256=o["search_rgb_sha256"])
            ev=dict(id=eid,game_id=gid,source_id=sid,segment_id=s['id'],src_start_ms=src,src_end_ms=src,bbox=[v/wh for v,wh in zip(box,(w,h,w,h))],pointer=json.dumps(pointer,separators=(',',':')))
            d['evidence'].append(ev);reason=o['reason']
            status='known' if o['status']=='machine_candidate' else 'not_visible' if reason=='declared_occlusion' else 'ambiguous' if reason in ('ambiguous_templates', 'conflicting_ocr') else 'unknown'
            require((status=='known')==(o['value'] is not None),'Invalid candidate value')
            d['facts'].append(dict(id=fid,game_id=gid,round_id=None,subject_id=subject,field='perception.candidate.'+field,pov_id=s['pov_id'],start_ms=lo,end_ms=lo+1,available_ms=None,mode='inferred',status=status,value=o['value'],confidence=None,run_id=rid,access='retrospective',note=json.dumps({'label_status':'unadjudicated','reason':reason,'raw_score':o['raw_score'],'method':o['method'],'reference_assets_sha256':o.get('reference_assets_sha256'),'temporal_scope':'single_sample_ms_bucket','underlying_field':field},separators=(',',':'))))
            d['fact_evidence'].append(dict(id='link_'+token,fact_id=fid,evidence_id=eid))
    require(extractor_version is not None, "Empty observation stream")
    validate(d);return d
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('observations',type=Path);p.add_argument('mapping',type=Path);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    with a.observations.open() as f:d=build((json.loads(l) for l in f if l.strip()),json.loads(a.mapping.read_text()),filehash(a.mapping),filehash(a.observations))
    with a.out.open('x') as f:json.dump(d,f,indent=2);f.write('\n')
    print(json.dumps({'validated':True,'facts':len(d['facts']),'evidence':len(d['evidence']),'real_games':sum(x['dataset_class']=='real' for x in d['games'])}))
if __name__=='__main__':main()
