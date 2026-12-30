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
