# Set 19 current-patch visual reference matcher

## Verified modern reference catalog

- Teamfight Tactics Set 19: Prismatic Tour, live patch 19.2 on 2026-12-30. Riot Data Dragon 16.24.1 was verified against latest and NA realm metadata. It contains 94 canonical IDs and 93 exact English names (Akali True Damage and K/DA are separate).
- All 188 official PNG references validated: 94 square, 94 splash, 12,102,579 bytes. Pinned source pointers and checksums recorded; no art file bundled. Nine official regional-language name sets map the same canonical IDs. Patch 19.1 and 19.2 champion metadata entries agree.
- These 2D references are NOT board models, gameplay frames or a real-match training corpus. The image matcher is train-free, and thresholds are calibrated only on generated transforms of the reference artwork.

## Results and limitations

| Domain | Correct top-1 ranks | Correct admitted | Wrong known admitted | Known abstained | Artificial unknown false admits |
|---|---:|---:|---:|---:|---:|
| Ordinary generated transformations | 940/940 | 851 | 0 | 89 | 3/600 |
| Hard generated transformations | 800/940 | 372 | 0 | 568 | 2/600 |
| Named in-game shop slots, patch unknown | 5/5 | 3 | 0 | 2 | not measured |
| Third-party app named icons | 6/8 | 0 | 0 | 8 | not measured |

Synthetic ordinary precision among all admissions is 99.65%; p95 ~1.1 ms per pre-cropped query on this cloud CPU. These queries reuse official art in the reference bank. Artificial unknowns are noise, geometric textures and mixed art, not unseen gameplay champions. The actual shop test has five slots (four unique names) in one 1600x900 game board published by HexForge in December 2026. It is an independent visual source, but not five independent games. Actual capture patch/date and match ID were unverified; Set 10/Set 19 names and imagery may overlap. The app domain is counted separately. No independently dated current real board identity accuracy has been established. Shop-ROI localization, hidden scene gating, game-independent sample coverage and full pipeline latency were not measured here.

## Reproduction

Python 3.10+, NumPy and Pillow. From this folder:

    python fetch_catalog.py --workers 4
    python build_aliases.py
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python icon_retrieval.py

The official latest-version assertion deliberately fails after a new patch ships. Create separately pinned future catalogs and calibrate. Do not rely on a moving latest URL for reproducibility.

Source package includes original code, canonical IDs, factual reference metadata, URL pointers and integrity hashes. No external source screenshots, artwork, local file paths, per-row labels, official template feature vectors or trained weights included. Reference feature bank is constructed locally from permitted assets.

## Source scope
- [Riot TFT developer documentation](https://developer.riotgames.com/docs/tft)
- [Official 19.1 patch notes](https://teamfighttactics.leagueoflegends.com/en-us/news/game-updates/teamfight-tactics-patch-19-1/)
- [Official 19.2 patch notes](https://teamfighttactics.leagueoflegends.com/en-us/news/game-updates/teamfight-tactics-patch-19-2/)
- [Riot developer policies](https://developer.riotgames.com/policies/general)
- [Riot fan content legal policy](https://www.riotgames.com/en/legal)

Riot's developer resource distribution does not establish unrestricted ML training or redistribution rights. This prototype is for noncommercial offline post-game visual reference research only, not gameplay automation or immediate gameplay assistance. Confirm product registration and specific usage scope with Riot before wider distribution. Copyrighted artwork is retained privately and not bundled. Riot Games does not endorse or sponsor this project.

## Exact 19.2 3D model-reference experiment and negative transfer

CommunityDragon publishes a documented, volunteer-created model catalog for the separate TFT client. It is not an unrestricted art or ML licensing source. The factual catalog maps 94/94 official canonical IDs to one base model each using exact package IDs or the documented champion-key link (Ahri and Seraphine alias cases). The index is pinned to the exact 19.2 source build. We verified 105 local GLB sources (94 base + 11 explicitly named forms), 134,791,140 bytes. Only visual model/texture/animation resources were inspected, no audio/video or external resource URLs. None of those asset files is included in the public repository.

The compact Blender 4.3.2 CPU renderer produced 520 unique views from the 105 sources; 205 had a real idle/attack animation track. Five pose opportunities lacked a suitable named track. Seven views were low quality, and one champion had no usable gallery due to distant stray mesh vertices. We did not count blank renders as successful identity evidence. The 93-ID gallery versus held-out generated camera/pose queries produced:

| Generated same-model domain | Correct ranked top1 | Correct admitted | Wrong known admitted | Known withheld | Artificial OOV false admits |
|---|---:|---:|---:|---:|---:|
| Ordinary heldout poses | 453/600 | 187 | 6 | 407 | 1/300 |
| Stress heldout poses | 313/600 | 102 | 13 | 485 | 1/300 |

The ordinary ID-disjoint OOV experiment admitted 132/492 known correctly, 3 known incorrectly, 2/66 withheld model-ID queries incorrectly, and 2/300 procedural negatives incorrectly. These are render+augmentation experiments on the same source models, NOT independent gameplay footage or production accuracy.

**Actual visual transfer failed.** Seven separately annotated, independently corroborated body crops from six official November 2026 pre-release Set19 staged demo sources were fixed before predictions. The compact matcher ranked only 1/7 correct in top-3 and withheld all seven. The separately reviewed December contextual K'Sante showcase candidate was not in top-3 and was withheld. No trusted real board identity output. The 26 staged and 23 December additional geometry-only crops lacked canonical identity labels and cannot measure classification accuracy. They remained unknown; no automatic assignment. The body matcher is research-only. The December source is a published contextual showcase, not direct tooltip or proven match truth.

A separate actual official staged Set19 shop-card image from November (five printed names, directly reviewed ROI) gave 5/5 correct top-1 rankings, four correct admitted, zero wrong and one withheld using the unchanged 2D reference threshold. This is one staged source, not five independent games or a live-19.2 validation. Together with the capture-patch-unverified HexForge source, two shop-domain images contain ten named card opportunities and seven correct admissions. Keep these domains separate from 3D board identity.

Reproduce metadata and compact model renders locally only after lawful source scope review:

    python fetch_3d_metadata.py
    python build_3d_catalog.py
    python fetch_3d_full.py
    blender -b -t 2 --python render_3d_references.py -- --full --compact --resume
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python full_board_reference_eval.py

The input query interface is local post-game still-image only; it has no gameplay hooks, screen capture or trusted identity promotion. It returns explicit unknown plus review-only candidates. Keep source art/GLBs, generated renders, feature banks and source screenshot crops private.

- [CommunityDragon TFT model documentation](https://www.communitydragon.org/docs/games/tft-models)
- [CommunityDragon exact champion metadata documentation](https://www.communitydragon.org/docs/games/tft-numbers)
- [CommunityDragon fair use](https://www.communitydragon.org/docs/getting-started/caching)
- [CommunityDragon FAQ](https://www.communitydragon.org/docs/faq)
- [Riot official Set19 overview](https://teamfighttactics.leagueoflegends.com/en-us/news/media/tft-set-19-prismatic-tour-overview/)

The fan-project source notice and applicable developer-policy obligations remain separate from a license to redistribute assets or derived model weights. No raw or transformed game visuals are published.
