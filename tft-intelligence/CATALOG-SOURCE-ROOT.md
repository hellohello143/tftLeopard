# Build the agent catalog from complete local sources

A public source-only checkout omits eight JSONL inputs. The build now exits with an actionable missing-input error rather than a traceback. Use the existing release database for read-only queries, or explicitly select a complete authorized local reference source tree:

```sh
python agent_catalog.py --db /path/to/catalog.sqlite build --source-root /path/to/authorized/tft-intelligence
```

The source-relative paths in emitted records remain unchanged. SQLite closes the staging connection on all code exits, the integrity check also runs under Python's optimized mode, and failed input imports preserve an existing destination. The original approved 5,647-record build remains byte-identical (SHA-256 514c88b6a26a85d62d5ad9a1eafaac86b8e500fa8db48a0fa8330a1dee69f9db). Generated tests cover missing input, explicit-root build, optimized Python, and malformed input cleanup; this is not new gameplay data.
