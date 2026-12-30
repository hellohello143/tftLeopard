"""Score a frozen official-art matcher against pre-reviewed shop slot records.

Match only the art ROI; the printed name is a separate pre-recorded label.
Verify the source and all crop hash bindings. Empty slots use the art inset
of the first occupied card from that frame. No decisions are accepted as facts.
"""
import argparse, collections, hashlib, json, time
from pathlib import Path
from PIL import Image
from icon_retrieval import ReferenceMatcher, summarize

def sha(data): return hashlib.sha256(data).hexdigest()

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--sources',type=Path,required=True)
    p.add_argument('--manifest',type=Path,required=True)
    p.add_argument('--aggregate',type=Path);args=p.parse_args()
    root=Path(__file__).resolve().parent
    cat=json.loads((root/'catalog.json').read_text())
    matcher=ReferenceMatcher(cat,root/'private')
    th=json.loads((root/'PUBLIC-REFERENCE-AGGREGATE.json').read_text())['threshold']
    names=collections.defaultdict(list)
    for r in cat['rows']:names[r['display_name_en_US']].append(r['canonical_id'])
    data=json.loads(args.manifest.read_text())['rows']
    grouped=set();frames=set();results=[]
    for fr in data:
        image=(args.sources/fr['source_file']).resolve()
        assert args.sources.resolve() in image.parents
        filehash=sha(image.read_bytes())
        assert filehash==fr['source_sha256'] and filehash not in frames
        frames.add(filehash);grouped.add(fr['source_group'])
        im=Image.open(image).convert('RGB');assert list(im.size)==fr['dimensions']
        full=next(s for s in fr['slots'] if s['art_roi'])
        offsets=[a-b for a,b in zip(full['art_roi'],full['card_roi'])]
        for slot in fr['slots']:
            card=slot['card_roi']; assert sha(im.crop(card).tobytes())==slot['card_pixel_sha256']
            if slot['art_roi']:
                art=im.crop(slot['art_roi'])
                assert sha(art.tobytes())==slot['art_pixel_sha256']
                assert sha(im.crop(slot['printed_name_roi']).tobytes())==slot['name_pixel_sha256']
                candidates=names[slot['printed_name']];assert len(candidates)==1
                truth=candidates[0]
            else:
                assert slot['occupancy']=='visible_empty' and slot['printed_name'] is None
                art=im.crop([v+o for v,o in zip(card,offsets)]);truth=None
            t=time.perf_counter_ns();rank=matcher.rank(art)
            results.append((truth,'card_art' if truth else 'empty_art',rank,(time.perf_counter_ns()-t)/1e6))
    out={'source_images':len(frames),'source_groups':len(grouped),'unique_named_ids':len({r[0] for r in results if r[0]}),
         'threshold':th,'private_manifest_sha256':sha(args.manifest.read_bytes()),'results':summarize(results,th),
         'scope':'Four development frames of one creator-reported Dec 12 19.1c match, derivative static screenshots vs 19.2 catalog. Source-bound pre-reviewed art crop and printed-name truth. Score excludes image decoding, finding rectangles and OCR. Not board-body identity, not full-frame, not independent matches. No later heldout game used or thresholds tuned. Private images and individual predictions not exported.'}
    if args.aggregate:
        with args.aggregate.open('x') as f:f.write(json.dumps(out,indent=2,sort_keys=True)+'\n')
    print(json.dumps(out,indent=2))
if __name__=='__main__':main()
