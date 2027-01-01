# Public definition catalog, v1

Agents can search the two first-party schema dictionaries bundled in the public
source checkout without a prebuilt SQLite database, complete private reference
archive, account, access token, model, external download or FTS extension.
This is an explicit **partial catalog**; the existing full `agent_catalog.py`
and historical discovery tools remain unchanged.

From the repo root (Python 3.9+ standard library):

```sh
python -B tft-intelligence/public-definition-catalog-v1/search.py describe
python -B tft-intelligence/public-definition-catalog-v1/search.py search reforge --corpus item_event
python -B tft-intelligence/public-definition-catalog-v1/search.py search gold --limit 5
python -B tft-intelligence/public-definition-catalog-v1/search.py get item_event item_reforged
```

All results are one JSON object: explicit covered and excluded full-catalog
corpora, match count, returned count, truncation flag, records with original
source-relative path, stable key and original evidence requirements. An empty
result means no match **in this partial dictionary**, not absence of a
mechanic or observation. Search matches all distinct Unicode word prefixes
(casefolded; underscore separates words), prioritizes the number of exact
token hits, then corpus/key order. This is lexical discovery, not gameplay
inference or a ranking of evidence confidence.

The 359 field definitions and 32 item-event types are exact pinned source
dictionaries from commit d3dbb84fc9d57aa25a29c82bd01369eb8919506b, not collected game
records or implemented detector counts. The eight excluded full-catalog
corpora require other inputs. No historical outcomes, static provider rows,
challenge locators, gameplay footage or model outputs are loaded. If either
dictionary changes, this version fails closed; use matching source bytes or a
deliberately reviewed later version. Existing catalog builds still require
their full authorized inputs. This v1 creates no database and writes no files.
