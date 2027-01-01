# Generated decision-time quickstart v1

This standalone lane demonstrates the current schema/agent adapter at dependency baseline `506fcf3b9b965cd1735689d186e4ef0faf152290`. It is independent of the historical broad quickstart, not a migration of its pins or an evaluation of real footage.

From a trusted source checkout containing this directory and the exact five dependency blobs identified in PINS.json:

```sh
python tft-intelligence/agent-quickstart-decision-v1/demo.py
cd tft-intelligence/agent-quickstart-decision-v1
python -m unittest test_demo
```

The script verifies bounded bytes against the SHA-256 and Git blob hashes, rejects symlinked dependencies, and then executes fixed CLI commands on a private temporary copy of the five verified dependency files. It builds only the included generated fixture and deletes its temporary database. The adapter is JSON-in/JSON-out, not an MCP server. No external data or network is needed. No caller-provided command, request, source DB, footage, or path is executed by the demonstration. Source checkout and pin manifest must themselves be trusted; this is not a sandbox for arbitrary source.

The host binds game `game-A`, player POV `pA`, and cutoff 200 ms. Two conflicting gold claims are retained at 100 ms; the equip event is unavailable at 199 ms and becomes available at 200 ms. Both decision operations refuse timestamps above cutoff, research is refused in decision mode, and a model-supplied POV override is refused. The output is only aggregate software-test counts. No game-state extraction accuracy, live-decision support, actual evidence availability, rights, or source independence is established.

If dependencies drift on main, stop and use the matching historical source files from the named baseline in a separate trusted checkout with this additive directory. Do not rewrite pins, bypass verification, or modify the earlier quickstart. Test counts and expected output apply only to the generated fixture.
