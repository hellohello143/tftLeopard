# Portable evidence ancestry retrieval

The research-only evidence query now seeds its recursive SQL directly with the selected fact or event ID instead of constructing a variable-length list of bind parameters for every ancestor. The fixed-parameter CTE preserves the deduplicated sorted ancestry IDs, linked evidence and source records; event evidence remains after fact evidence. The database format, existing research-not-decision-time view and other visibility checks are unchanged.

A valid generated release with 1,050 derived hops and 1,053 unique ancestors previously failed on an SQLite connection constrained to 999 bind variables. The revised query returns the same fact and event result on constrained and unrestricted connections. Two new regressions and 40 existing schema tests passed. No production gameplay data, model predictions or accuracy evidence are included.
