# Native body-only label editor

A small local-file editor for the separate body-review receipt workflow. Existing selected-panel review intentionally has no exhaustive body/negative attestation; this focused editor closes that interaction gap without changing or replacing it. The visual anchor is the real native source raster, not UI decoration. The dark utility palette adopts the neighboring annotation tool's low-glare canvas, clear geometry colors and visible focus treatment. No third-party JS, images, fonts, network connection or server.

## Use

Open **index.html** directly from this directory in a current desktop browser. Keep it alongside its CSS and two JS files. A browser that allows the Web Crypto SHA-256 API for local files is required. Select your private body-v2 intake JSON and a matching exact source, then select **Verify and open**. Only the native source whose computed SHA uniquely matches an intake row and original raster dimensions is displayed. The source ID and hash remain visible. No rights field is used as authorization or changed, and no labels are loaded automatically.

- Select the actual scene. Drag body boxes, or enter exact native integer left/top/right/bottom values via the keyboard. Every box uses half-open original-raster pixel coordinates. A body describes visible spatial geometry only; no unit name, identity, owner or tile is assigned.
- Choose visibility, local zone or a supported neutral kind with an explicit observed evidence note. For an unresolved portion, draw an **Ignore box** instead. Actor boxes cannot overlap ignored portions.
- The mint outline marks the checked region; select **Review region** to specify a smaller examined portion. A partial region stays diagnostic. The fit/zoom controls scale the display only.
- Commit each rectangle. Select a saved annotation to update or delete it. Undo reverts up to 100 geometry/scene operations. All geometry or scene edits, including undo, clear both coverage/empty attestations.
- **Exhaustive** is a manual assertion available only for a known full-frame scene with no ignored area. Declaring a full exhaustive scene with zero body boxes requires a second explicit verified-empty assertion. Partial or ignored review remains diagnostic, never an automatic negative. Unknown scene cannot export until reviewed.
- Download a geometry-only JSON. It has exactly the six draft fields accepted by `../body-review-receipts/review_receipts.py record`. It has no reviewer's signature, receipt, adjudication, permission, canonical identity or automatic truth. Use the original exact private manifest and source ID when recording, then follow the receipt workflow with another independent reviewer and explicit human adjudicator. The separate Python source/rights/group checks remain authoritative.

This editor operates only on bounded static PNG or ordinary metadata-free JPEG inputs: no PNG animation or eXIf, no JPEG EXIF/XMP/ICC or multi-image metadata (APP1/APP2 marker pattern conservatively rejected even in compressed or metadata payloads), no trailing data. Browser raster dimensions must agree with the encoded header and exact intake. These restrictions prevent silently labeling a browser-oriented raster; they may conservatively reject otherwise valid images. Do not overwrite, orient, or implicitly convert the original to get a match. If capture generates a native PNG, admit its exact original bytes separately through intake. Visual comparison in browser may vary slightly with decode/color management; source review CLI checks original SHA and dimensions, not actual human independence or truth.

Use private storage, don't serve this editor publicly, and start a fresh session for each reviewer/source without the other reviewer's labels. Local script/style loads and locally created source/download Blob URLs are the only runtime dependencies. Browser CSP disables network connections and external assets. Export does not upload content. The app displays source IDs and reads the manifest locally only to find an exact SHA/dimension match; it does not sign or persist a manifest. The existing strict Python CLI rejects invalid/duplicate-key manifest JSON and still requires genuine explicit rights and source/group review before any training.

## Validation

Run from this directory:

```sh
node --check geometry.js
node --check editor.js
node --test test_geometry.js
python -B -m unittest -v test_receipt_roundtrip.py
```

14 Node generated geometry/state/header tests passed: fractional CSS geometry and reversed drag, clamping/half-open edges, zero-area/invalid boxes, immutable update/delete/reset, overlap/duplicate refusal, checked region and exhaustive/empty gating, scene policies, neutral evidence, strict geometry-only output, exact source matching, and conservative raster metadata checks. A real generated static PNG/JPEG header roundtrip from Pillow was independently checked with Node, including rejection of EXIF orientation. The generated geometry traversed the previously released receipt CLI subprocesses and exact reviewed manifest hash checks; the unapproved rights stayed unchanged and the existing v2 admission validator refused the result. These tests exercise software behavior, not annotation accuracy.

Optional actual-browser harness:

```sh
CHROMIUM_PATH=/path/to/installed/chromium python -B browser_smoke.py
```

It creates original generated PNGs, opens the local file, exercises hash matching, actual pointer and keyboard coordinate editing, deletion/undo, zoom and narrow layout, positive and explicitly empty download, and checks for page errors/external HTTP requests. It requires installed Playwright and a functioning Chromium; no automatic browser install or download. **Not executed here:** the local Chromium wrapper exists but its actual binary and local Playwright browser executable are unavailable. The harness exits 2 with clear explanation in this environment. No browser visual, pointer-event or download claim is made based on the Node tests. No actual gameplay inputs, model training, inference, accuracy measurement or private receipt is part of this release.
