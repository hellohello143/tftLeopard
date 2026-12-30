# Historical reference corpora (not a VOD timeline)

These are genuine source-derived **historical** annotations and terminal outcome records. Their match/patch provenance is incomplete. Never treat the source image detections as board states, the historical outcomes as timelines, or the two corpora as linked. No source pixels or player identifiers are included.

## RF100 - external object-detection annotations

- Author credit: Lukas D. Ringle (original Roboflow dataset); Roboflow 100 benchmark by Floriana Ciaglia, Francesco Saverio Zuppichini, Paul Guerrie, Mark McQuade and Jacob Solawetz, [arXiv:2211.13523](https://arxiv.org/abs/2211.13523).
- Original [Roboflow Universe v1](https://universe.roboflow.com/roboflow-100/team-fight-tactics/dataset/1); [pinned mirror](https://huggingface.co/datasets/LibreYOLO/team-fight-tactics/tree/bb86f9450fffa8b0ad4a012b9c41ef7487341aa7).
- Annotation/reference license stated at both upstream release and mirror: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Upstream game imagery may carry separate rights. No images are copied to this package.
- Changes: converted all normalized YOLO labels into JSONL; added class names, stable source-relative references, source SHA256, and LFS expected image checksum/size. Normalized boxes remain unmodified. All label paths were retrieved at the pinned revision, verified against Git blob identities, and paired with a pointer. Images **not fetched**; their SHA256 is declared by the upstream pointer, not locally verified.
- 1,581 referenced images, 3,038 boxes, 59 classes; mirror's train/valid/test splits preserved as metadata. No exact duplicate image hashes between splits by pointer, but source-family and near-duplicate leakage are **not** ruled out. Many files are artificial background composites per filenames. Never claim these are verified natural TFT gameplay screenshots. Source dataset was exported April 2023, source patch/set unspecified.
- Reproducible import: use a sparse checkout of labels at the pinned SHA (with Git LFS smudge disabled), then `python reference/import_rf100.py <checkout> reference/rf100`.

## Legacy trait/placement summaries

- Original [WanleiZhang/TFT](https://github.com/WanleiZhang/TFT/tree/cd6479ce45a78c7540af6be9ae8d2105c6786c82), repository license [CC0-1.0](https://creativecommons.org/publicdomain/zero/1.0/); copied license in this directory. Original readme describes processing Riot API match data. Riot upstream terms still apply; review data usage and redistribution for public releases.
- 2,785,280 byte source SQLite downloaded from pinned commit, SHA256 373dc7ec2b54254d0bc58d952a353052c9be474c08582382f5126eede156ac23; SQLite integrity check passed. **Do not redistribute the original DB** from this project: it contains player identifiers. Derived output discards all PUUIDs and native match IDs. Stable within-release ordinal keys are generated from original group/row ordering.
- Source 1,288 Match rows collapse to 617 distinct groups. 4,858 terminal participant rows, 40,751 reported trait slot values, 51 distinct source trait strings (some may be internal placeholders). 603 groups have eight distinct placements in 1–8, 14 are partial/invalid, 12 individual placements zero become null with their raw values preserved. Match timestamp, region, specific patch/set, original unit/item inventories, decisions and intermediate outcomes unavailable. `source_trait_n_raw` is copied, not asserted as a specific gameplay statistic.
- Do not treat the historical results as modern Set 19, or pool across sets; names contain Set2/Set3 IDs but are not normalized to patch. Not suitable for a leakage-safe player-group split or causal training due to missing identifiers and chronology.
- Reproducible import: obtain the original SQLite at the pinned source and run `python reference/import_legacy_matches.py <source.sqlite> reference/legacy_matches` on the authorized local copy.

## Usage boundaries

External data and synthetic integration tests have separate namespaces and paths. Never append these references to the ground-truth temporal corpus. Use reference data for historical sanity checks, source mapping and detector experimentation under applicable licensing. Keep commercial/public releases gated by Riot's policy and media permissions.
