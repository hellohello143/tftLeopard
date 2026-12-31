# Manual field localization did not rescue HUD OCR

Four prelaunch 2026 editorial stills (one source group) have frozen manual HUD field rectangles on original and derived images. We compared the cached, unchanged guarded 640 pipeline to a generic reader on those fixed 640 rectangles. The complete transformed image and its byte hash matched the original freeze, not a fresh reconstruction from crops. Every field, including hidden fields, went through the same reader with no visibility prefilter. The generic policy was predeclared at 0.85 with agreement in at least two of three fixed views. Numbers are compared by type and exact value after the unmodified field grammar. These hand-marked rectangles are approximate field regions, not exact glyph outlines.

| Path | Stage | Own level | Gold | Visible abstentions | Wrong | Hidden withheld |
|------|-------|-----------|------|---------------------|-------|-----------------|
| Frozen end-to-end baseline | 2/4 | 1/2 | 3/3 | 3 | 0 | 3/3 |
| Generic PP-OCRv6 tiny with manually located field | 0/4 | 0/2 | 1/3 | 8 | 0 | 3/3 |

The generic path recovered none of the baseline's three misses and lost five correct readings. Both the region and the recognition pipeline differ; this is not proof the regions caused failures. A negative feasibility result on prior development data, not a benchmark of current gameplay. No hidden-field candidate, new training, 1024-stage inference, promotion or GitHub change. All detailed data remain private. The 352.307 ms measurement covers one sequential run over 12 fields after model load, not full-frame or warmed throughput.

With approved private inputs and pinned runtime available, running `python -B replay.py` produces aggregate JSON. The published file contains no pixels, raw strings, source-level references or per-image model output. Four generated contract tests require no private data: `python -B -m unittest -q`.
