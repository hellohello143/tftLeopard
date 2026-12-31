# Reproduce the V1 and V2 HUD software fixtures

Use [V2.2](../LOCAL-HUD-BENCHMARK-V2.2.md) for new work. This optional helper reproduces 44 **historical generated tests**, not a model benchmark. V1/V2 were pinned to the then-current 5,991-byte QA source. Do not replace the newer QA code in your checkout.

In a full clone with Python 3 and Pillow installed:

    python tft-progress/historical-hud-replay/replay.py

The helper reads the [exact historical file](https://github.com/hellohello143/tftLeopard/blob/bd0d37af862a8ea3cf5f4167caf58403f87e4aec/tft-vnext-train/modern-hud-qa/code/audit_contract.py) from local Git history (blob 41a076c3fd17a2af5ac8f13455163941872788e4). SHA-256: 4c48d85e960bf005c36b705795bc1d802092406182986a2a78cb7d14076ac7fb. If the old commit is not in your shallow clone, supply an exact saved copy with `--archived-contract PATH`. It verifies that file and six current source/test files before running only the historical generated tests in a temporary checkout-shaped directory. No network, media, source labels, or generated weights are needed. It never rewrites the working tree or the immutable manifests.

Verified the original GitHub blob's SHA-256 and ran the archived-file route: 44/44 generated tests passed on Python 3.12.16. The runner is not a sandbox for untrusted code.
