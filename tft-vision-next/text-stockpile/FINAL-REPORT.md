# TFT Atlas text stockpile — final verification

**Verified local historical data, not trained vision data.**

**1,520,560 terminal composition/outcome variants** from 1,743,694 accepted source records across four completed corpora; 188,941 source-local match groups and 187,786 internally complete, conflict-free eight-placement groups.

| Corpus | Source rows | Exact unique terminal variants | Source-local groups | Complete conflict-free | Conflicting |
|---|---:|---:|---:|---:|---:|
| ranked2020 | 399,998 | 399,778 | 49,981 | 49,965 | 7 |
| ranked2022 | 554,768 | 331,854 | 40,344 | 39,205 | 1,139 |
| set4_2021 | 748,928 | 748,928 | 93,616 | 93,616 | 0 |
| set65_2022 | 40,000 | 40,000 | 5,000 | 5,000 | 0 |

All 1,743,694 accepted rows have provenance. No parse rejects. 1,146 groups have conflicting source variants; nine are incomplete without conflict. Source-local groups are *not* deduplicated across corpora or the prior Atlas release; never advertise them as unique global matches. Final boards and placement cannot reconstruct shop rolls, combat sequence, item combines, decision context or historical action timing.

## Static reference
113,471 source-key patch rows across 95 CDN versions, 419 successful official source responses: 35,262 exact distinct (kind, provider ID, stripped payload) groups. 129 HTTP 403 and one persistent non-JSON response excluded; 505 CDN version-index entries are not all TFT catalogs.

| Type | Patch rows | Distinct source IDs | Version coverage |
|---|---:|---:|---:|
| anomalies | 61 | 61 | 1 |
| arena | 748 | 144 | 6 |
| augments | 34,223 | 2,068 | 93 |
| champion | 13,816 | 1,146 | 92 |
| encounters | 25 | 25 | 1 |
| item | 40,684 | 2,027 | 93 |
| queues | 48 | 16 | 5 |
| regalia | 152 | 27 | 6 |
| region-portals | 245 | 122 | 4 |
| six-cost-drop-rates-data | 31 | 31 | 1 |
| stage-round-data | 53 | 53 | 1 |
| tactician | 11,348 | 2,064 | 6 |
| trait | 11,962 | 773 | 93 |
| unlockable | 75 | 75 | 2 |

Also 357 factual 2024 catalog entries (set label conflict disclosed), 106 companion-2020 records and 618 set-6.5 item/trait/augment mappings. No source game art, images, audio or video included. Each dataset retains source URLs, publisher license declarations, exact response/archive/member SHA256, byte lengths, source rows and local grouping keys in the final manifest and SQLite tables.

## How to use each file
Download a gzip database from your Library, decompress it using a gzip utility, and use query.py in this package with the decompressed file name. Example:

    gzip -dk export-set4_2021.sqlite.gz
    python query.py --db export-set4_2021.sqlite game set4_2021 1
    python query.py --db export-ranked2022.sqlite ranked ranked2022 --placement 1 --limit 3
    python query.py --db riot-static-final.sqlite find 16.23.1 item Nashor

For SQL-capable agents, inspect tables: entities/sources for static data; match_rows/origins/groups/source_files/corpora for terminal data; historical_catalog for the small 2024 file. Query groups where has_conflict=0 and n_placements=8 and min_placement=1 and max_placement=8 when requiring complete groups. Preserve source corpus and patch key, do not join by name or numeric item ID alone. No API credentials needed.

## Saved archive receipts (all uploaded successfully; compressed SHA256 in FINAL-MANIFEST.json)
- export-ranked2020.sqlite.gz — 94,569,577 bytes
- export-ranked2022.sqlite.gz — 109,283,238 bytes
- export-catalogue2024.sqlite.gz — 14,571 bytes
- riot-static-final.sqlite.gz — 14,491,217 bytes
- export-set65_2022.sqlite.gz — 13,694,661 bytes
- export-set4_2021.sqlite.gz — 199,065,160 bytes

## Rights and limits
Publisher datasets declare CC0; those declarations do not confer a license over Riot copyrighted content, trademarks, game assets or any third-party media. The official static provider is Riot, not CC0. This is a private research reference, not a blanket authorization for public/commercial release or model training. Native IDs stripped, raw PUUIDs discarded; reproducibility locators may permit authorized source-row lookup. Review terms before expanding distribution.

Primary sources:
- https://developer.riotgames.com/docs/tft
- https://developer.riotgames.com/terms
- https://www.kaggle.com/datasets/gyejr95/tft-match-data
- https://www.kaggle.com/datasets/teckmengwong/team-fight-tactics-matches
- https://www.kaggle.com/datasets/mariuszmackowski/teamfight-tactics-fates-challenger-euw-rank-games
- https://www.kaggle.com/datasets/cmsc320tftproject/cmsc320-tft-challenger-dataset-set-65
- Additional factual catalogs/dictionaries and candidates: source-manifest.json, next-sources.json and README.md.
