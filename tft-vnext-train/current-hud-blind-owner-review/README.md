# Owner-local blind review for prepared current HUD screenshots

The existing native body/detail-panel reviewer and body-pair protocol cover
their own evidence. The existing current-screenshot HUD diagnostic has had a
manual JSON template but no visual literal review editor. This opt-in helper
fills that small gap for three fields only: stage-round token, level and gold.

**Private local files only.** Use an already authorized prepared sample
directory plus the exact sample SHA from `current-screenshot-diagnostic/diagnostic.py
prepare`. No hosting, network requests, new external captures, predictions,
weights, identity suggestions or auto labels. The self-contained HTML embeds
the approved PNGs in private local bytes; **do not share or publish it**.
The owner should set access controls and keep separate reviewers blind. A
viewer is not proof of actual independence/rights. All output is restricted
to private diagnostic scope, not model qualification.

From this directory on an approved local installation:
```sh
python -B review.py make --directory /approved/samples \
  --sample-sha SAMPLE_SHA --reviewer reviewer-one \
  --review-root /approved/private-review-one --confirm-owner-local-private-review
```
This creates a new owner-only 0700 review folder (if absent), 0600 HTML and
session JSON using exclusive filenames. The command returns a session digest.
Open the private HTML in a local browser. No server is necessary. Scroll the
whole prepared analysis PNG at its original analysis pixel dimensions.
If the sample route is explicitly resized or the source is a rendered
screenshot, the page does **not** claim native capture. It shows the original
source raster dimensions/hash and prepared viewport/analysis RGB hash; the
original source family and route remain bound via the existing exact source
manifest and sample digests. No new split is invented; private diagnostic only.

Choose each field and evidence state, drag a tight token rectangle or enter
exact integer half-open edges, and inspect that crop at 2× or 4× integer
nearest-neighbor magnification. Magnification never edits the source or
establishes missing detail. Readable fields require exact literal and reason.
Enter *only the complete token*: a stage such as a two-part round token, or
the visible digits for level/gold. Leading zeros are preserved in
`raw_literal` alongside the existing integer value. Empty input is not zero.
For partial/obscured, hidden, unreadable, unknown/ambiguous, or not applicable,
explicitly clear the literal/rectangle and record a reason; the value remains
null. The minimal existing HUD protocol has no empty-state numeric field.
Each field must be explicitly recorded before downloading the private draft.
No global keyboard listener intercepts text; inputs/buttons and drag are local.

Freeze the draft with the session SHA:
```sh
python -B review.py freeze --directory /approved/samples \
  --sample-sha SAMPLE_SHA --reviewer reviewer-one \
  --review-root /approved/private-review-one --session-sha SESSION_SHA \
  --draft /approved/downloads/reviewer-reviewer-one-draft.json \
  --confirm-owner-local-private-review
```
The wrapper verifies the unchanged private sheet/session, exact prepared sample
bytes, image shape, review membership, integer coordinates and raw literal
conversion. It retains the complete validated draft and delegates the
authoritative freeze to the existing HUD helper, which hashes the original
analysis RGB crop, not the zoom. The resulting
`reviewer-reviewer-one-frozen.json` is compatible with the existing HUD
diagnostic scorer; the extra raw literal is private evidence. Output paths are
exclusive; an interrupted partial allocation should be examined and reissued
under a new explicit alias, not overwritten or treated as completed.

For a second reviewer, use an independent lowercase alias and separate private
review root; create a fresh blank sheet from the **same sample SHA** without
showing the other review or prediction. Optional separate non-merging comparison:
```sh
python -B review.py compare --directory /approved/samples \
  --sample-sha SAMPLE_SHA --left /approved/private-review-one/reviewer-reviewer-one-frozen.json \
  --left-sha LEFT_TRUTH_SHA --right /approved/private-review-two/reviewer-reviewer-two-frozen.json \
  --right-sha RIGHT_TRUTH_SHA --adjudicator reviewer-three \
  --review-root /approved/private-adjudication --confirm-owner-local-private-review
```
A separate exclusive comparison records exact per-field agreement of status,
raw literal, typed value, rectangle and ROI hash; disagreements remain explicit.
It does not average boxes, replace labels, merge truth or prove rater independence.
All three aliases must differ and both freezes bind the same exact sample.
It is not a qualifying adjudication protocol or authority to train.

Seven generated-only tests pass, including two separately named blank private
replicas, exact sample/ROI hash, raw `00` preserved with typed zero, null vs
false zero rejection, tamper/ROI/reviewer failure, non-merging disagreement and
append-only comparison, JS logic and syntax checks. This run did **not** test
the HTML interactively in a browser, open actual gameplay or run model inference.
The public package includes only source/HTML template/JS/tests/docs, never the
generated review sheet, session, labels, source PNGs or predictions.
