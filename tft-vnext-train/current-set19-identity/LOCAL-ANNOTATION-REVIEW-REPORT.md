# Local source-bound annotation review

Offline utility for manually reviewing stills or explicitly timestamped local frame sequences. It complements machine geometry-review CLI and automatic recognizers; no model receives a label or input from the review UI. No internet, external upload, login, source scraping, or automatic identity. Source and all review documents remain on the user's computer. Local temporary review UI binds only `127.0.0.1`; exact raster is served in memory as canonical Pillow RGB PNG (the original file SHA is preserved). No earlier reviewer records are exposed by the UI. Each review uses a distinct caller-supplied reviewer identity and exclusive output path. IDs are not authenticated; actual independence is the review operator's responsibility.

## Quick start

Create a manifest with `schema_version: "tftleopard-local-annotation/1.0"` and `sources` array. Each source row contains:

```json
{
  "source_id": "source-a",
  "file": "local/frame-a.jpg",
  "sha256": "<64 lower-case hex original-file SHA-256>",
  "native_size": [1280, 720],
  "group_key": "creator-or-capture-group",
  "scene_key": "underlying-scene-a",
  "same_scene_upgrade_of": null,
  "timing": null
}
```

Use `same_scene_upgrade_of` to reference an explicitly same-group, same-scene lower-resolution original; native width and height must both increase and exact source hash must differ. Exact raster bytes cannot claim independent group/scene. The `coverage` command separately reports raster rows, exact unique rasters, group count, declared distinct scenes, same-scene resolution upgrades and explicitly timed rows. These counts do not prove source independence or capture timing.

Optional `timing` is `{asset:{file,sha256,kind}, index:{file,sha256}, frame_id}` using the existing `timed_inference_scheduler.py` timestamp index. The local asset/index are verified; exact indexed raster hash, dimensions, explicitly reviewed PTS/time base and basis must match. Untimed still remains null. No thumbnail timestamps or sequence association inferred.

Run from the module directory (Python, Pillow, NumPy; optional Chromium/Playwright for browser smoke tests):

```bash
python annotation_review.py --base /path/to/private --manifest /path/to/private/sources.json serve \
  --source source-a --reviewer reviewer-one --output /path/to/private/reviews/a-one.json
```

Open the printed loopback URL in your browser. A reviewer can draw/adjust multiple exact source-local candidate boxes using mouse or keyboard. `P/N/B/R` select panel/name/body/relation, arrows move pending native rectangle (Alt for larger step), Shift+arrows resize, Enter commits, Backspace clears. Use the visibility selector for visible/partial/hidden/unknown. Partial/unknown/hidden names never carry a literal claim. A visible literal requires an exact name ROI inside the panel. Body roles are explicit frame-local proposals, including uncertain actor, avatar, prop and effect; no global unit identity. Relation options distinguish directly reviewed visible selection, contextual selection, not observed, and unknown. A direct review requires visible plausible body, local overlapping selection evidence, and explicit no unresolved competing target. Mark uncertain or context-only when not clear.

Run a fresh server session and different output for reviewer two, then compare:

```bash
python annotation_review.py --base /path/to/private --manifest /path/to/private/sources.json compare \
  --left /path/to/private/reviews/a-one.json --right /path/to/private/reviews/a-two.json \
  --output /path/to/private/reviews/a-consensus.json
```

CLI `record` accepts an independent draft JSON from another local annotator, validates/hash-binds the exact ROIs and writes an exclusive review. `coverage` prints manifest counts only. The review service is loopback only, local-origin/token checked on save, strict fields, no CORS or arbitrary path access, and rejects overwrite. Do not expose this service through a proxy, tunnel, or public listen address.

## Comparison and compatibility

Both reviews are revalidated against exact original raster/manifest and raw RGB ROI hashes. Exact literal and visibility must agree; geometry requires at least 0.5 overlap IoU (review correspondence criterion, not model truth). Body matches require mutually unique spatial correspondence and equal role/visibility; ambiguous/unmatched crops appear as discrepancies rather than forced matching. First review's exact bbox/hash retained, alternative reviewer bbox/hash and both review-document SHA preserved; no rounded/averaged coordinates. Partial bodies remain uncertain broad-only proposals. Agreeing context-only linkage stays context-only, and does not become a direct association. Distinct reviewers on different rasters, including same-scene upgrades, cannot manufacture same-source consensus.

Private compare JSON includes:

- `palette_query_panel_review`, `palette_query_body_proposals` compatible with prior `PaletteTargetQuery` exact reviewed literal and frame-local proposal API. Unknown literal withheld, no automatic rank/identity computed by this tool.
- `selected_panel_evidence_record` compatible with `export_selected_panel(...)` and Atlas still-evidence graph. Direct source-local selection record is emitted only if both supplied reviewers agree direct relation, unique corresponding body, overlapping exact evidence, and no unresolved competing target. No item ID, canonical unit ID, deployment or owner. Contextual relation retains separate manual consensus status; no direct graph edge.
- `competitor_set_complete_verified:false`, explicit discrepancy list, unknown canonical identity/owner/deployment/item identity/temporal relation. Caller-supplied time evidence only in private source metadata; exported still graph remains still-only. No claim of cross-scene tracking or identity.

## Verification and limits

12 generated contract tests passed: native/crop SHA, visibility and direct relation failures, two-review consensus, contextual withholding, conflicting literal, ambiguous correspondence, duplicate reviewer, tampered crop/source, same-scene upgrade accounting, duplicate raster cross-group rejection, exact optional timestamp and no overwrite. Generated direct selection was exported through existing Atlas validator with one source-local relation and no known unit identity; this checks software compatibility, not real annotation reliability.

Generated local loopback HTTP smoke passed: exact displayed RGB SHA, JavaScript syntax via Node, local-origin/token rejection, invalid draft rejection, successful source-bound save/reload, duplicate save refusal. Optional Playwright browser smoke harness is included for local installations; visual browser interaction was not executed because the cloud Chromium wrapper's actual executable and Playwright browser cache were absent. No actual game screenshots, no model runs, no dataset acquisition, and no real-world annotation/accuracy claim. Source-local review and double-review consistency are preparatory tooling, not the user's gated 1000-image benchmark.
