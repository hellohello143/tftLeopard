"""Strict, provenance-preserving conversion of independently manually reviewed RF100 still rows."""
import argparse,collections,json,pathlib,hashlib
from PIL import Image
from finetune_stills import dump,sha,FIELDS
def main(source,output):
    source=pathlib.Path(source)
    plan=json.loads((source/'predeclared-selection.json').read_text())
    selected={x['image_sha256_from_lfs']:x for x in plan['selected']}
    rows=[];vis={'readable':'visible','visible':'visible','hidden':'hidden','not_visible':'not_visible','unreadable':'unreadable','ambiguous':'unreadable'}
    for split in ('train','calibration','test'):
      for line in (source/(split+'-labels.jsonl')).read_text().splitlines():
        if not line.strip():continue
        x=json.loads(line);s=selected[x['source_sha256']]
        if x['split']!=split or s['split']!=split or x['source_date']!=s['source_date'] or x['local_name']!=s['local_name'] or x['source_id']!=s['image_id']:raise ValueError('manual label does not match predeclared selected source')
        path=source/'private'/x['local_name'];assert sha(path)==s['image_sha256_from_lfs']
        with Image.open(path) as im:crop=im.convert('RGB').crop(x['roi_xyxy'])
        g=x['manual_ground_truth'];v=vis[x['visibility']]
        if v!='visible' and g is not None:raise ValueError('unavailable field label must be null')
        rows.append({**x,'source_split':s['source_split'],'source_revision':s['source_revision'],'source_license':s['source_license'],'date_group':s['source_date'],'manual_visibility':v,'roi_sha256_pixels_rgb':hashlib.sha256(crop.tobytes()).hexdigest()})
    by=collections.defaultdict(list)
    for r in rows:by[r['source_sha256']].append(r['field'])
    if len(by)!=len(selected) or any(sorted(v)!=sorted(FIELDS) for v in by.values()):raise ValueError('all predeclared selected sources must be reviewed once per field; a failed source must be explicitly adjudicated before training')
    dump(output,rows)
    print('frozen normalized labels',len(rows),'unique source frames',len(by),'sha256',sha(output),flush=True)
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('source');a.add_argument('output');args=a.parse_args();main(args.source,args.output)
