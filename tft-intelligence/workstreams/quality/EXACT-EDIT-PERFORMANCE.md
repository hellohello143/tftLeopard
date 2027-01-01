# Exact OCR evaluation performance

The unit-cost Levenshtein implementation short-circuits equality/empty inputs and removes common prefix/suffix before dynamic programming. This preserves distance; OCR model scores and metric definitions are unchanged.

A generated test compares against the previous full matrix for 14,641 Unicode string pairs and longer controls. A full 6,000-unit synthetic evaluation workload (60% exact, 30% one edit, 10% empty; strings 2–24 characters) returned an identical report. Seven alternating paired runs measured median 445.63 ms before and 34.76 ms after (approximately 12.8×). This is evaluation runtime on that generated workload, not model inference latency or human-annotated accuracy.

17 evaluator tests passed. Browser reviewer testing was not performed successfully because the Chromium executable was missing; the reviewer code was not changed.
