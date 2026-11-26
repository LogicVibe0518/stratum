# M17b — The photo model, live: photo search switched on

**Status:** built by Claude, 26 Nov 2026, from Rushil's photo lab (`ml/photos`, stages
1–7). Stage 8 of the lab: the model leaves the laptop and runs in the product.

**Review flags:**
- **The image build downloads about 300 MB** (`infra/models/fetch.py`, standard library
  only) from this repo's `siglip-w8-v1` release. Every file is checked against
  `infra/models/siglip.lock.json` (SHA-256); a wrong file stops the build.
- **New CI job `photo-model`** downloads the same files and runs
  `test_photo_model_live.py` on GitHub's x86 runners.
- **Model licence:** SigLIP is Apache-2.0. The release files are a modified form;
  `infra/models/LICENSE-siglip.txt` and `NOTICE-siglip.md` say so and what changed.
- **Memory:** each process that uses the model holds about 370 MB more, loaded on the
  first chat edit or draft that needs it. Both the API (chat edits run there) and the
  worker (drafts) can load it: budget about 0.75 GB more on Railway.
- No migration, no RLS, auth or token change, no spec change, no prompt change.

## Why

Live, 26 Nov, Lone Star Roofing: "on the right image I need the man showing thumbs up"
switched to the two-photo design and added the **wrong** photo, then said "Finding a
photo by what is in it is not switched on yet". The same failure as Sparkle Squad on
6 Oct, which M17a was built to fix: M17a shipped switched off until the lab's files
were stitched in, and they never were.

## What changed

1. **The towers, again** (`ml/photos/quantize_w8.py`). Every MatMul in both towers is
   now ONNX Runtime's MatMulNBits: weights in 8 bits (symmetric, one scale per block of
   128), multiplied in float32. Nothing is retrained.
2. **`infra/models/`**: the lock, the two small files (`settings.json` with the search
   line, `types.json` = the lab's probe, byte for byte), the fetcher, licence and notice.
3. **Dockerfile**: fetches into `/opt/stratum-models/siglip` in its own layer (cached
   until `infra/models` changes; outside `/app`, so the `chown` does not copy it) and sets
   `STRATUM_SIGLIP_DIR` and `STRATUM_SIGLIP_LOCK`.
4. **`photo/understand.py`**: `installed()` reads the lock that `STRATUM_SIGLIP_LOCK` names.
   Unset (a laptop, CI): no model, exactly as before. Set to a missing file: an error.
5. **Tests**: `test_model_fetch.py` (lock vs committed files, checking, https only),
   `test_photo_model_live.py` (real model: tokens, text parity on this CPU, a photo's
   vector and type), `test_photo_understanding.py` (the lock variable).
6. **`make photo-model`** puts the model on a laptop (optional).

## Numbers (cloud x86, Stratum's own serving code, `ml/photos/cases.jsonl`, 48 cases)

| Towers | Size | Worst cosine vs PyTorch (text / photo) | R@1 | Held-out right / ask / wrong | RAM added |
|---|---|---|---|---|---|
| fp32 / fp32 (reference) | 813 MB | 1.00000 / 1.00000 | 1.000 | 38 / 7 / 3 | 915 MB |
| lab's pick: photo fp32, text int8 per-channel | 483 MB | 0.94906 / 1.00000 | 0.971 | 35 / 10 / 3 | 477 MB |
| **shipped: both 8-bit weights, fp32 maths** | **296 MB** | **0.99997 / 0.99983** | **1.000** | **38 / 7 / 3** | **368 MB** |

- The int8 text tower depends on the CPU: worst cosine 0.995 on the Mac (lab), 0.949 on
  an Intel server with VNNI, **0.868 on x86 without VNNI** (emulated with
  `qemu-x86_64 -cpu Haswell-v4`: pairs of int8 products saturate in 16 bits). Railway's
  and GitHub's CPUs are x86. Weight-only quantization never puts activations in 8 bits,
  so there is nothing to saturate.
- The photo tower: dynamic int8 failed in the lab (activation outliers, 0.927). Weight-only
  8-bit keeps 0.99983, so it ships at 106 MB instead of 372 MB.
- **Search line 0.008086**: the geometric middle of the cheapest range (0.007659–0.008538,
  cost = asks + 3 × wrong swaps), measured with the server's code, one query at a time,
  as the lab's stage-5 note asked. Held-out = leave one client out.
- "man showing thumbs up" → lone-star-roofing-08, probability 0.98 (line 0.008).
- The only miss of the lab's pick ("man in check shirt", a near-tie) is right with the
  shipped towers.

## After the merge (Railway rebuilds both services)

1. Railway build log: `image.onnx: downloaded, 105.6 MB, checked` (and four more lines).
2. Demo → Lone Star Roofing → a post → "use the photo of the man giving a thumbs up":
   the photo swaps; no "not switched on yet".
3. Railway memory: about +0.37 GB on each service after its first chat edit or draft.

## For the ADR (Rushil writes it)

Why weight-only 8-bit and not int8 (CPU-dependent numbers; saturation without VNNI);
why the line moved from the lab's 0.0087 to 0.0081; why the model loads in both
processes; why a GitHub release and not Hugging Face (one account, same pinning by
hash); what you would try next (static int8 with calibration, a smaller model).
