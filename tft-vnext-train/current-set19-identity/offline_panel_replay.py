"""Source-bound offline replay for explicitly supplied time-addressable frames.

Consumes exact local raster, asset, timestamp-index, geometry and independent
review document hashes. Context/PTS/selection semantics are externally
reviewed assertions, not independently verified by this program. No guessed
PTS, chronological interpolation, automatic ownership or canonical propagation.
"""
from __future__ import annotations
import argparse,hashlib,io,json
from pathlib import Path
from PIL import Image
from panel_body_track import PanelBodyTracker,from_geometry,digest,rational_time
from icon_retrieval import features
from shop_evidence_cascade import ROOT,sha,normalize
SCHEMA='tftleopard-offline-panel-replay/1.0'
def file_checked(base,ref):
    if not isinstance(ref,dict) or not isinstance(ref.get('file'),str) or not digest(ref.get('sha256')):raise ValueError('invalid exact local file reference')
    p=(base/ref['file']).resolve()
    if base.resolve() not in p.parents or not p.is_file():raise ValueError('path outside authorized replay root')
    h=hashlib.sha256()
    with p.open('rb')as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    if h.hexdigest()!=ref['sha256']:raise ValueError('source or evidence SHA mismatch')
    return p
def doc(base,ref):
    return json.loads(file_checked(base,ref).read_text())
def crop_checked(im,box,h):
    if not isinstance(box,list) or len(box)!=4 or any(type(v)is not int for v in box) or not digest(h):raise ValueError('invalid crop reference')
    l,t,r,b=box;w,ht=im.size
    if not 0<=l<r<=w or not 0<=t<b<=ht:raise ValueError('crop outside source raster')
    c=im.crop(box).convert('RGB')
    if sha(c.tobytes())!=h:raise ValueError('crop RGB SHA mismatch')
    return c
def source_bound(r,h):
    if not isinstance(r,dict) or r.get('source_sha256')!=h:raise ValueError('cross-source review record')
    return r
def reviewed(r):
    return isinstance(r,dict) and r.get('reviewed') is True and isinstance(r.get('reviewer_id'),str) and bool(r['reviewer_id'])
def unique_lookup(locale):
    rows=json.loads((ROOT/'PATCH-LANGUAGE-ALIASES.json').read_text())['rows'];locale=locale.replace('-','_')
    return lambda text:{k for k,ls in rows.items()if locale in ls and normalize(ls[locale])==normalize(text)}
class Replay:
    def __init__(self,manifest,base):
        self.base=Path(base).resolve();self.manifest=manifest
        if manifest.get('schema_version')!=SCHEMA or not isinstance(manifest.get('frames'),list) or not {'schema_version','asset','locale','frames'}<=set(manifest) or set(manifest)-{'schema_version','asset','locale','frames','timestamp_index'}:raise ValueError('unknown replay schema')
        # Require an explicit original local asset or user-provided sequence
        # file. Hash verification does not independently establish its PTS.
        self.asset=manifest.get('asset');file_checked(self.base,self.asset)
        if self.asset.get('kind')not in ('user_provided_video','user_provided_frame_sequence','generated_fixture_sequence'):raise ValueError('unsupported asset kind')
        locale=manifest.get('locale')
        if not isinstance(locale,str):raise ValueError('explicit locale required')
        self.tracker=PanelBodyTracker(unique_lookup(locale));self.index={}
        indexref=manifest.get('timestamp_index')
        if indexref is not None:
            index=doc(self.base,indexref)
            expected_basis='generated_fixture_pts' if self.asset['kind']=='generated_fixture_sequence' else 'reviewed_explicit_pts'
            if index.get('asset_sha256')!=self.asset['sha256']or index.get('basis')!=expected_basis:raise ValueError('timestamp index asset or basis mismatch')
            for r in index['rows']:
                h=r.get('source_sha256');pts=r.get('pts');tb=r.get('time_base')
                if not digest(h) or type(pts)is not int or not isinstance(tb,list)or len(tb)!=2 or not all(type(v)is int and v>0 for v in tb)or h in self.index or not reviewed(r):raise ValueError('invalid reviewed explicit timestamp row')
                self.index[h]=r
            self.time_basis=index['basis'];self.index_sha=indexref['sha256']
        else:self.time_basis='timestamp_unknown';self.index_sha=None
    def next_frame(self,entry,prior_sha):
        if set(entry)!={'raster','native_size','review','geometry'}:raise ValueError('unknown frame replay fields')
        p=file_checked(self.base,entry['raster']);h=entry['raster']['sha256'];im=Image.open(p).convert('RGB');dims=list(im.size)
        if dims!=entry['native_size']:raise ValueError('native frame dimensions mismatch')
        ref=entry['review'];d=source_bound(doc(self.base,ref),h)
        if d.get('frame_size')!=dims:raise ValueError('review raster dimensions mismatch')
        ctx=source_bound(d.get('context'),h);f={'source_sha256':h,'frame_size':dims,
          'asset_sha256':self.asset['sha256'],'view':ctx.get('view','unknown'),'phase':ctx.get('phase','unknown'),'viewed_owner_id':ctx.get('viewed_owner_id'),'camera_id':ctx.get('camera_id'),'segment_id':ctx.get('segment_id'),'stage':ctx.get('stage'),'context_verified':reviewed(ctx),'context_evidence_id':ref['sha256']}
        patch=ctx.get('patch_evidence')
        if patch:
            pd=source_bound(doc(self.base,patch),h);f.update(patch=pd.get('patch'),patch_verified=reviewed(pd),patch_evidence_id=patch['sha256'])
        else:f.update(patch=None,patch_verified=False)
        explicit=self.index.get(h)
        if explicit is not None:
            f.update(pts=explicit['pts'],time_base=explicit['time_base'],temporal_provenance_verified=True,timestamp_evidence_id=self.index_sha)
        else:f.update(pts=None,time_base=None,temporal_provenance_verified=False)
        interval=d.get('interval') or {}
        same=interval.get('source_sha256')==h and interval.get('previous_source_sha256')==prior_sha and prior_sha is not None and reviewed(interval)
        f.update(continuity_clear_verified=same and interval.get('clear_continuity') is True,
                 continuity_review_id=ref['sha256'] if same else ref['sha256']+':initial_anchor_context' if prior_sha is None and reviewed(ctx) else None,camera_cut=interval.get('camera_cut') if same else None,roster_change=interval.get('roster_change') if same else None)
        # Independent reviewed geometry document; check exact source and body
        # ROI pixels. Raw guessed owner/contact is never repaired here.
        g=source_bound(doc(self.base,entry['geometry']),h);assert g['frame_size']==dims
        positions={r['observation_id']:r for r in g['positions']};body_reviews={}
        for k,o in d.get('body_reviews',{}).items():
            source_bound(o,h)
            if k not in positions:raise ValueError('reviewed body missing geometry')
            crop=crop_checked(im,positions[k]['bbox_xyxy_px'],o['crop_rgb_sha256'])
            derived=features(crop).astype(float).tolist()
            body_reviews[k]={'source_sha256':h,'body_review_verified':reviewed(o),
               'body_review_id':ref['sha256']+':'+k,'visible':o.get('visible'),
               'owner_id':o.get('owner_id'),'appearance':derived,'appearance_model_id':'native-rgb-edge16-reference-feature',
               'appearance_evidence_id':o['crop_rgb_sha256']}
        bodies=from_geometry(f,g,body_reviews);anchors=[];literal=[]
        for o in d.get('selection_reviews',[]):
            source_bound(o,h)
            crop_checked(im,o['name_bbox'],o['name_roi_sha256']);crop_checked(im,o['association_bbox'],o['association_roi_sha256'])
            # Name/association reviewed statements are caller's evidence, not
            # classifier outputs. Preserve literal raw display separately.
            if reviewed(o) and o.get('printed_name_verified')is True and isinstance(o.get('printed_name'),str):
                direct=bool(o.get('association_verified')is True and o.get('association_kind')in ('unambiguous_visible_selection','verified_continuous_click_selection') and o.get('body_id')in {x['body_id']for x in bodies})
                literal.append({'source_local_body_id':o.get('body_id') if direct else None,'printed_name':o['printed_name'],'name_crop_sha256':o['name_roi_sha256'],'association_reviewed':direct})
            anchors.append({'source_sha256':h,'body_id':o.get('body_id'),'association_kind':o.get('association_kind'),
                'association_verified':reviewed(o)and o.get('association_verified')is True,
                'printed_name_verified':reviewed(o)and o.get('printed_name_verified')is True,
                'printed_name':o.get('printed_name'),'name_evidence_id':o['name_roi_sha256'],'association_evidence_id':o['association_roi_sha256']})
        prior_view=self.tracker.step(f,bodies,anchors)
        time_known=rational_time(f)is not None
        # Keep exact provenance; time and ownership never fabricated by visual rank.
        return {'source_sha256':h,'asset_sha256':self.asset['sha256'],'source_time_basis':self.time_basis if time_known else 'timestamp_unknown',
          'pts':f['pts']if time_known else None,'time_base':f['time_base']if time_known else None,
          'timestamp_evidence_sha256':self.index_sha if time_known else None,'review_evidence_sha256':ref['sha256'],
          'geometry_evidence_sha256':entry['geometry']['sha256'],'raw_literal_name_observations':literal,
          'body_outcomes':prior_view,'interpolated':False,'scope':'Explicit supplied raster/time evidence, reviewer assertions are not independently verified by this program. Propagation remains review hypothesis only.'}
    def replay(self):
        result=[];previous=None
        for entry in self.manifest['frames']:
            row=self.next_frame(entry,previous);previous=row['source_sha256'];row['record_sha256']=sha(json.dumps(row,sort_keys=True,separators=(',',':'),allow_nan=False).encode());result.append(row)
        return result
def query(records,*,track_id=None,source_sha256=None):
    """Return only recorded samples, no generated timestamps, extrapolation or hold."""
    if track_id is None and source_sha256 is None:raise ValueError('explicit query key required')
    out=[]
    for row in records:
        verify={k:v for k,v in row.items()if k!='record_sha256'}
        if row.get('record_sha256')!=sha(json.dumps(verify,sort_keys=True,separators=(',',':'),allow_nan=False).encode()):raise ValueError('replay record checksum mismatch')
        if source_sha256 is not None and row['source_sha256']!=source_sha256:continue
        bodies=[b for b in row['body_outcomes']if track_id is None or b.get('track_id')==track_id]
        if bodies or (source_sha256 is not None and track_id is None):
            out.append(dict(source_sha256=row['source_sha256'],pts=row['pts'],time_base=row['time_base'],source_time_basis=row['source_time_basis'],body_outcomes=bodies,interpolated=False,record_sha256=row['record_sha256']))
    return out
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='cmd',required=True)
    r=sub.add_parser('replay');r.add_argument('--manifest',type=Path,required=True);r.add_argument('--base',type=Path,required=True);r.add_argument('--out',type=Path,required=True)
    q=sub.add_parser('query');q.add_argument('--replay',type=Path,required=True);q.add_argument('--track-id');q.add_argument('--source-sha256')
    a=p.parse_args()
    if a.cmd=='replay':
        records=Replay(json.loads(a.manifest.read_text()),a.base).replay()
        with a.out.open('x')as f:json.dump(records,f,indent=2)
        print(json.dumps({'recorded_frames':len(records),'private_review_output_written':True}))
    else:print(json.dumps(query(json.loads(a.replay.read_text()),track_id=a.track_id,source_sha256=a.source_sha256),indent=2))
