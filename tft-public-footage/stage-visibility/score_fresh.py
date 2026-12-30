"""Score only after frozen predictions and independent private truth are supplied."""
from evaluate import *
def main():
    p=P.parent/'identity-expansion';truthp=p/'experiment/private/fresh-core-truth.json';predp=PRIV/'fresh-label-free.json';truth=json.loads(truthp.read_text());pred=json.loads(predp.read_text());lookup={(r['local_name'],r['field']):r for r in truth};count=collections.defaultdict(collections.Counter)
    for r in pred:
        for f,a in r['fields'].items():
            t=lookup[r['source'],f];q=p/'private'/r['source'];assert sha(q)==t['source_sha256']==r['source_sha256'];crop=Image.open(q).convert('RGB').crop(t['roi_xyxy']);assert hashlib.sha256(crop.tobytes()).hexdigest()==t['roi_sha256_pixels_rgb'];v=a['ocr']['value'];g=t['manual_ground_truth'];c=count[f];c['readable']+=g is not None;c['correct']+=g is not None and g==v;c['wrong']+=g is not None and v is not None and v!=g;c['abstain']+=g is not None and v is None;c['hidden_false_accept']+=g is None and v is not None;c['exact_localized']+=a['candidate_roi']==t['roi_xyxy']
    total=collections.Counter()
    for v in count.values():total.update(v)
    print(json.dumps({'by_field':{k:dict(v) for k,v in count.items()},'all':dict(total),'truth_sha256':sha(truthp),'prediction_sha256':sha(predp)},indent=2))
if __name__=='__main__':main()
