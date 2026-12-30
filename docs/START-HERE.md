# Start here

Run the [Set 19 identity example](../README.md#try-it) with the Python standard library, or use the instructions below to try OCR. The public examples run offline. Historical experiments can require private assets.

```sh
python scripts/check_public.py --core
```

## 1. Public generated OCR demo

From the repository root, using Python 3.12:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-public.txt
python tft-vnext-train/runtime-demo/ocr_runtime.py demo
python scripts/check_public.py
```

The command uses the published synthetic tiny stage/level reader and exact two-model agreement for gold. The included checkpoints and runtime code are hash-pinned. A verified local execution of the matching source files generated four text crops: stage 3-2 and gold 10 emitted candidates, level 7 and gold 0 were withheld. A null value is an abstention, not a gold value of zero.

The runtime prints candidate-only JSON with provenance fields including:

- field, typed value or null, raw score and rejection reason;
- source/crop hash, ROI and reviewed geometry;
- selected reader and its model artifact hashes;
- candidate-only and retrospective flags; no confirmed gameplay fact or authorization to publish.

The full check command also verifies the identity aggregate, HUD audit, inference contracts, matching and temporal scheduling. These checks use public inputs and leave the research results untouched.

## 2. Unified generated inference

Install the prerequisites of the [pretrained OCR registry](../tft-vnext-train/pretrained-ocr/README.md) only if you have verified local weights. Then use the [unified tool](../tft-public-footage/integration-qa/code/README.md):

```bash
python tft-public-footage/integration-qa/code/test_contracts.py
python tft-public-footage/integration-qa/code/unified_inference.py \
  --workspace . --ocr pp-tiny --out generated-candidates.json demo
```

The second command requires the pinned, lawfully obtained local PP-OCRv6 Tiny ONNX model and runtime. No model downloads are triggered by inference. The source-only integration CLI includes an optional entity reader with a verified checkpoint digest; it keeps identity and occupancy unknown. Private real-data weights are not part of this checkout.

## 3. Explore the structured data prototype

Read the [Atlas foundation](../tft-intelligence/README.md), [schema](../tft-intelligence/workstreams/schema/README.md), [acquisition](../tft-intelligence/workstreams/acquisition/README.md) and [vision](../tft-intelligence/workstreams/vision/README.md) workstreams. Some original tests/examples require generated fixtures or approved private inputs that are deliberately omitted from the public repository.

## 4. Reproduce research, not live gameplay

Use independently authorized stills or completed-game recordings, reviewed source permissions, exact file hashes, and calibrated regions. Follow the experiment-specific manifests and split rules. Do not reinterpret a public viewing link as permission to acquire, train on or republish content.

See the [benchmark notes](BENCHMARKS.md), [roadmap](ROADMAP.md) and [public release inventory](../PUBLIC_RELEASE.md).
