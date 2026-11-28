# SigLIP in Stratum: what was changed

The photo model's files (`image.onnx`, `text.onnx`, `spiece.model`, downloaded from this
repository's `siglip-w8-v1` release) are a modified form of **SigLIP base**
(`google/siglip-base-patch16-224`, revision `7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed`),
by Google, licensed under the Apache License 2.0 (`LICENSE-siglip.txt`). Stratum is not
affiliated with or endorsed by Google. The rest of this repository keeps its own licence.

Changes made:

1. **Exported to ONNX** (Oct 2026, `ml/photos/05-onnx.ipynb`): the image and text towers as
   two graphs, each ending in a unit-length vector.
2. **Weights stored in 8 bits** (Nov 2026, `ml/photos/quantize_w8.py`): every MatMul
   replaced by ONNX Runtime's MatMulNBits (8-bit, symmetric, blocks of 128), computed in
   full precision. No retraining; no change to what the model was trained on.

`spiece.model` is SigLIP's own tokenizer, unchanged. `settings.json` and `types.json`
(committed in `infra/models/siglip/`) are Stratum's: the preprocessing, the search line and
the photo-type probe trained in `ml/photos` (stage 6).
