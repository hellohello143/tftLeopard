"""Private geometry diagnostic replay. Prediction never reads source labels."""
import os

for key in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[key] = '1'

import argparse
import collections
import hashlib
import json
import math
import statistics
import time
from pathlib import Path

import joblib
import numpy as np
from PIL import Image
from scipy.optimize import linear_sum_assignment

from model import predict_array, ious

CODE = Path(__file__).resolve().parent
ROOT = CODE.parent
SOURCE = ROOT.parents[1] / 'modern-global-acquisition/private'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text())


def exact_counts(predicted, references):
    overlaps = ious(np.asarray(predicted, np.float64).reshape(-1, 4),
                    np.asarray(references, np.float64).reshape(-1, 4))
    if not len(predicted) or not len(references):
        return 0, [0.] * len(references)
    # Maximize the number of threshold matches before optimizing total IoU.
    weight = (overlaps >= .5) * (min(len(predicted), len(references)) + 1 + overlaps)
    i, j = linear_sum_assignment(weight, maximize=True)
    return int((overlaps[i, j] >= .5).sum()), overlaps.max(0).tolist()


def check_freeze(freeze):
    for name, digest in freeze['checksums'].items():
        if sha(ROOT / name) != digest:
            raise ValueError('freeze checksum mismatch: ' + name)


def predict(inputs, freeze, out, repeat):
    if repeat < 1:
        raise ValueError('repeat must be positive')
    frozen = read(freeze)
    check_freeze(frozen)
    artifact = joblib.load(ROOT / 'private/body-objectness.joblib')
    rows = []
    for source in read(inputs)['rows']:
        image_path = SOURCE / source['source_file']
        if sha(image_path) != source['source_sha256']:
            raise ValueError('source checksum mismatch')
        with Image.open(image_path) as image:
            image = image.convert('RGB')
        if list(image.size) != source['source_dimensions']:
            raise ValueError('source dimensions mismatch')
        common = dict(source_sha256=source['source_sha256'], cohort=source['cohort'],
                      source_dimensions=list(image.size))
        if image.size != (1280, 720):
            rows.append(dict(**common, status='unsupported_size', candidates=[], timing_ms=[]))
            continue
        pixels = np.asarray(image, dtype=np.uint8)
        baseline = predict_array(pixels, artifact)
        times = []
        for _ in range(repeat):
            start = time.perf_counter_ns()
            result = predict_array(pixels, artifact)
            times.append((time.perf_counter_ns() - start) / 1e6)
            if result != baseline:
                raise ValueError('non-deterministic candidate predictions')
        for candidate in baseline:
            if (candidate['identity'] is not None or candidate['occupancy'] != 'unknown'
                    or candidate['evidence_status'] != 'unreviewed_candidate'):
                raise ValueError('candidate contains unsupported claims')
        rows.append(dict(**common, status='diagnostic_candidate_only',
                         candidates=baseline, timing_ms=times))
    check_freeze(frozen)
    out.write_text(json.dumps(dict(
        scope='private actual geometry diagnostic, no model updates, no approved game state, no identity',
        freeze_sha256=sha(freeze), inputs_sha256=sha(inputs), repeat=repeat, rows=rows),
        indent=2, allow_nan=False) + '\n')


def index_rows(document, role):
    if not isinstance(document, dict) or not isinstance(document.get('rows'), list) or not document['rows']:
        raise ValueError('invalid ' + role + ' rows')
    result = {}
    for row in document['rows']:
        if not isinstance(row, dict):
            raise ValueError('invalid ' + role + ' row')
        digest = row.get('source_sha256')
        if (not isinstance(digest, str) or len(digest) != 64
                or any(char not in '0123456789abcdef' for char in digest)):
            raise ValueError('invalid ' + role + ' source hash')
        if digest in result:
            raise ValueError('duplicate ' + role + ' source hash: ' + digest)
        cohort = row.get('cohort')
        if ((role == 'prediction' or 'cohort' in row)
                and (not isinstance(cohort, str) or not cohort or cohort == 'all')):
            raise ValueError('invalid ' + role + ' cohort')
        dimensions = row.get('source_dimensions')
        if ((role == 'prediction' or 'source_dimensions' in row)
                and (not isinstance(dimensions, list) or len(dimensions) != 2
                     or any(type(value) is not int or value <= 0 for value in dimensions))):
            raise ValueError('invalid ' + role + ' dimensions')
        result[digest] = row
    return result


def validate_boxes(boxes, dimensions, role):
    if not isinstance(boxes, list):
        raise ValueError('invalid ' + role + ' boxes')
    width, height = dimensions
    for box in boxes:
        if (not isinstance(box, (list, tuple)) or len(box) != 4
                or any(type(value) not in (int, float) or not math.isfinite(value) for value in box)):
            raise ValueError('invalid ' + role + ' box')
        x, y, right, bottom = box
        if not (0 <= x < right <= width and 0 <= y < bottom <= height):
            raise ValueError('out of bounds ' + role + ' box')


def score(pred, truth, out, aggregate):
    predictions = index_rows(read(pred), 'prediction')
    references = index_rows(read(truth), 'truth')
    if predictions.keys() != references.keys():
        raise ValueError('prediction and truth source hashes differ')
    for digest, prediction in predictions.items():
        reference = references[digest]
        if 'cohort' in reference and reference['cohort'] != prediction['cohort']:
            raise ValueError('cohort mismatch: ' + digest)
        if ('source_dimensions' in reference
                and reference['source_dimensions'] != prediction['source_dimensions']):
            raise ValueError('dimension mismatch: ' + digest)
        dimensions = prediction['source_dimensions']
        validate_boxes(reference.get('boxes'), dimensions, 'truth')
        candidates = prediction.get('candidates')
        if not isinstance(candidates, list) or any(not isinstance(c, dict) for c in candidates):
            raise ValueError('invalid candidates')
        validate_boxes([c.get('source_body_xyxy') for c in candidates], dimensions, 'prediction')
        if prediction.get('status') not in ('unsupported_size', 'diagnostic_candidate_only'):
            raise ValueError('invalid status')
        times = prediction.get('timing_ms')
        if (not isinstance(times, list)
                or any(type(t) not in (int, float) or not math.isfinite(t) or t < 0 for t in times)):
            raise ValueError('invalid timing')
        if prediction['status'] == 'unsupported_size' and (candidates or times):
            raise ValueError('unsupported source has results')

    rows = []
    sums = collections.defaultdict(lambda: dict(source_count=0, refs=0, proposals=0, match=0,
                                                miss=0, unmatched=0, unsupported=0, times=[], best=[]))
    for digest, prediction in predictions.items():
        boxes = references[digest]['boxes']
        proposals = [candidate['source_body_xyxy'] for candidate in prediction['candidates']]
        matches, best = exact_counts(proposals, boxes)
        rows.append(dict(source_sha256=digest, match=matches, refs=len(boxes),
                         proposals=len(proposals), best_iou_per_reference=best))
        for cohort in (prediction['cohort'], 'all'):
            total = sums[cohort]
            total['source_count'] += 1
            total['refs'] += len(boxes)
            total['proposals'] += len(proposals)
            total['match'] += matches
            total['miss'] += len(boxes) - matches
            total['unmatched'] += len(proposals) - matches
            total['unsupported'] += prediction['status'] == 'unsupported_size'
            total['times'] += prediction['timing_ms']
            total['best'] += best
    table = {}
    for cohort, total in sums.items():
        times = sorted(total.pop('times'))
        best = total.pop('best')
        precision = total['match'] / max(1, total['proposals'])
        recall = total['match'] / max(1, total['refs'])
        table[cohort] = dict(
            **total, label_relative_precision=precision, label_relative_recall=recall,
            label_relative_f1=2 * precision * recall / max(1e-12, precision + recall),
            mean_best_iou=float(np.mean(best)) if best else None,
            warm_timing=dict(calls=len(times), p50_ms=statistics.median(times),
                             p95_ms=times[math.ceil(.95 * len(times)) - 1]) if times else None)
    out.write_text(json.dumps(dict(scope='private geometry-only score', rows=rows), indent=2) + '\n')
    aggregate.write_text(json.dumps(dict(
        scope='Body-localization diagnostic only. Incomplete coarse reference; unmatched proposals are not necessarily false positives. No identity claims or authorization for deployment/training on real imagery.',
        table=table), indent=2, allow_nan=False) + '\n')
    print(json.dumps(table, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    subcommands = parser.add_subparsers(dest='mode', required=True)
    prediction_parser = subcommands.add_parser('predict')
    for name in ('inputs', 'freeze', 'out'):
        prediction_parser.add_argument('--' + name, type=Path, required=True)
    prediction_parser.add_argument('--repeat', type=int, default=3)
    score_parser = subcommands.add_parser('score')
    for name in ('pred', 'truth', 'out', 'aggregate'):
        score_parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    if args.mode == 'predict':
        predict(args.inputs, args.freeze, args.out, args.repeat)
    else:
        score(args.pred, args.truth, args.out, args.aggregate)
