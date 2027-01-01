# Elapsed timestamp advisory
Read a local, legacy tft-vision/0.3.1 JSONL observation stream and its exact profile bytes. No video decoding, OCR, writing, or calibration changes.

```
python audit_elapsed.py /local/observations.jsonl /local/profile.json
python -m unittest -v test_audit_elapsed
```

Reference implementation verified against vision.py Git blob 82a20ec34340f0767e5cac265b1eeea490a46cb2 (commit 7d956e4923c6d45d765d4f5143a1e7efbdbd1292); ocr_cache.py blob 264b85da7d4c7a3724accca39dc49491eed0b084. The reported blob identifies the reference arithmetic, not proof of which implementation generated the input.

For each supplied row compare legacy `round(absolute)-round(origin)` to `round(absolute-origin)` with exact rational arithmetic and Python ties-to-even, then count differences in hypothetical half-open profile interval membership, including gaps. Counts concern interval membership, not actual recognition, segment labels, or resolution validity. Requires integer microsecond boundaries, matching profile digest, source/asset metadata, and consistent legacy timestamps beginning at ordinal zero. Does not prove file provenance or detect a truncated tail; supply the complete successful decode. No row values, footage, or observations are included in the aggregate. These counts are advisory only; do not relabel or migrate existing profiles. A distinct versioned review/decoder clock contract is needed first.

Six generated unit tests and one local generated three-frame 30Hz FFmpeg legacy-decode smoke test passed; the latter reports one elapsed difference and one profile interval disagreement. No real media or accuracy claim.
