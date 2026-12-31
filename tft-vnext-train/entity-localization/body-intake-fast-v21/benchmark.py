"""Generated-data preparation cost, not a detector or HUD inference benchmark."""
import argparse
import json
import platform
import random
import statistics
import tempfile
import time
from pathlib import Path
import PIL
import numpy as np
from test_prepare_fast import fixtures, reference, fast


def run(frames=600,repeats=4):
    if not 6<=frames<=12000 or frames%6 or repeats<2 or repeats>12 or repeats%2:
        raise ValueError('frames must be a multiple of 6 in [6,12000]; repeats even in [2,12]')
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp);doc=fixtures(root,frames);manifest=root/'manifest.json';reference.dump(manifest,doc)
        # One untimed pass per implementation to initialize Python/Pillow and warm OS file cache.
        reference.prepare(manifest,root,root/'warm-old');fast.prepare(manifest,root,root/'warm-new')
        times={'reference':[],'indexed':[]};equal=True
        for i in range(repeats):
            items=[('reference',reference.prepare),('indexed',fast.prepare)]
            for name,fn in (items if i%2==0 else items[::-1]):
                t=time.perf_counter();fn(manifest,root,root/f'{name}-{i}')
                times[name].append(round(time.perf_counter()-t,6))
            equal&=all((root/f'reference-{i}'/f).read_bytes()==(root/f'indexed-{i}'/f).read_bytes()
                       for f in ('receipt.json','train.json','calibration.json','locked_test.json'))
        if not equal: raise AssertionError('private split output differs')
        idx=fast.NearIndex()
        for row in doc['sources']:
            _,im,_=fast.source_image(root/row['file'],row['sha256']);h=fast.compact_hash(im)
            assert not idx.cross_match(h,row['partition']);idx.add(h,row['partition'])
        # All three split sizes equal. Original scans cross-partition pairs on four validations.
        ref_comparisons=4*3*(frames//3)**2
    return dict(scope='CPU private split preparation on original generated noise fixtures; no gameplay or model inference',
                frames=frames,raster=[128,80],png=True,split_frames=frames//3,repeats=repeats,cache='one warmup both, alternating order',
                hardware=dict(system=platform.system(),architecture=platform.machine(),python=platform.python_version(),
                              pillow=PIL.__version__,numpy=np.__version__),
                split_files_byte_identical=equal, times_seconds=times,
                reference_median_seconds=statistics.median(times['reference']),indexed_median_seconds=statistics.median(times['indexed']),
                median_speedup=round(statistics.median(times['reference'])/statistics.median(times['indexed']),3),
                reference_source_decodes_per_seal=4*frames,indexed_source_decodes_per_seal=frames,
                reference_cross_split_hamming_checks_per_seal=ref_comparisons,
                indexed_cross_split_hamming_checks_per_seal=idx.distance_checks)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--frames',default=600,type=int);parser.add_argument('--repeats',default=4,type=int)
    a=parser.parse_args();print(json.dumps(run(a.frames,a.repeats),indent=2))
