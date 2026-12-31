# Current-catalog readiness: source-bound December 31 observation

The current public TFT patch and generic Data Dragon version string are not interchangeable. The local archive has split first-party response metadata across two manifests, so looking only at the newer historical stockpile's core table would incorrectly call these snapshots missing. This audit composes those **metadata records only**, never reads entity/item/unit payloads or makes gameplay API calls.

## Independently observed official metadata (2026-12-31 UTC)

- Riot's [19.2 patch notes](https://teamfighttactics.leagueoflegends.com/en-us/news/game-updates/teamfight-tactics-patch-19-2/) were published December 15 and record a December 18 mid-patch update, with the next patch expected January 6. The [official game-update index](https://teamfighttactics.leagueoflegends.com/en-us/news/game-updates/) lists 19.2 as the latest patch-note entry observed. This is marketing/public update context, not proven client deployment for every region or mode.
- Riot's [developer documentation](https://developer.riotgames.com/docs/tft) describes the Unreal export transition from 19.1, a TFT-specific update schedule and version/identifier/schema changes. It also notes that regional client versions can differ from Data Dragon. The new top-level TFT version example and generic CDN path version are separate labels, not an alias.
- The [generic version list](https://ddragon.leagueoflegends.com/api/versions.json) had 505 entries, first 16.24.1, with no 19.* entries. The [generic NA realm metadata](https://ddragon.leagueoflegends.com/realms/na.json) also reported 16.24.1 and en_US, but no explicit TFT-specific product key. The [generic language list](https://ddragon.leagueoflegends.com/cdn/languages.json) included locale tokens the TFT-specific developer docs say were removed in the new export. Generic realm/language listings are not evidence of a specific TFT PC build or locale/queue availability.

`OFFICIAL-OBSERVATIONS.json` records the source URLs, UTC observation timestamp, selected factual metadata and SHA-256s of canonical **observed JSON representations**. For version/realm/language sources these hashes were derived from full parsed JSON surfaced by the web tool; for documentation and update pages they hash selected paraphrased fact records, not the whole page. These are deliberately not presented as byte-for-byte HTTP response hashes. No original page HTML, assets or gameplay rows are stored.

## Local source audit

From this directory, Python 3.9+:
```sh
python readiness.py --marketing-patch 19.2 --set-id 19 --channel live_global \
  --platform pc --region NA --locale en_US --queue ranked --cdn-version 16.24.1
```
Optionally provide `--root` or `--version-db` to locate the existing trusted archive; optional `--client-build` is caller-declared only and never verified by this script. The audit is reproducible against the saved historical observations, not a live updater. Exact requested target labels are checked; no automatic substitution from date, aliases, related publisher versions, CN, PBE, mobile, unspecified queue or global rollout. The source metadata archive has only the exact inspected locale/version scope; unsupported locale queries receive no fallback. The local database is opened read-only with an authorizer allowing only the generic version-list table, not entity rows. The two local first-party source manifests are read as metadata only. Response SHA/bytes/provider-version fields are recorded assertions, not newly revalidated actual source response bytes.

Actual saved check: all 505 local version labels matched the full canonical observed version-list hash. The canonical web representation digest and local declared raw-response digest happened to equal `fe8d5a851924f3f2f23a4d06917a646a9b8ad4d949fbc3d8b5c60837691d87dc`; this is not a separate raw HTTP checksum verification. Eight required core response metadata records at the candidate CDN path 16.24.1 / en_US are present across:
- original Riot static manifest: champion, trait, augment, encounter, queue, unlockable and stage-round records;
- item workstream manifest: item response.

All these records declare provider version 16.24.1, not a verified 19.2 PC client build or proof the Dec 18 balance update is reflected. Presence of queue/stage-round metadata does not verify which queue/set belongs to an actual match. None of the endpoint payloads were opened. `LOCAL-CHECK.json` lists only response-level provenance and explicit unresolved checks.

**Conclusion:** source-metadata readiness exists at one candidate CDN coordinate, but exact global live TFT PC build is unresolved. The missing evidence is an independently verified TFT-specific patch/build/region/queue and post-hotfix snapshot mapping, not a reason to fetch duplicate assets or infer from dates. No actual match bridge, verified game build, temporal data, runtime/model validation or rights determination is supplied.

Seven generated metadata tests pass via `python -m unittest -v test_readiness`: split-manifest composition, exact label aliases, non-global/CN/mobile/PBE locale refusal, no queue/client-build promotion, duplicate item metadata refusal, mismatch in ordered version list, protected entity column denial and changed observation pin refusal. No gameplay inference or external gameplay/asset acquisition occurred.
