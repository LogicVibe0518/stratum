"""M17b: the real photo model, as the image ships it, on this machine's CPU.

Runs only where the model is (STRATUM_SIGLIP_LOCK and STRATUM_SIGLIP_DIR set, as the
image and CI's photo-model job set them); skipped on a laptop or in the main CI job.
With STRATUM_PHOTO_MODEL_REQUIRED=1 a missing model fails instead of skipping.

What a reviewer should be able to repeat back:
- `installed()` loads the files the lock names, and the model is the lock's model;
- the tokenizer gives exactly the lab's token numbers for the 12 parity queries;
- the text vectors match the lab's PyTorch fp32 reference to a cosine of 0.999 on
  this CPU (8-bit weights, full-precision maths: 0.99997 measured; the int8 tower this
  replaces fell to 0.868 on x86 without VNNI);
- a photo becomes one unit-length vector, and the probe answers in its own classes.
"""

from __future__ import annotations

import json
import os
from collections.abc import Iterator
from pathlib import Path

import numpy as np
import pytest
from PIL import Image
from stratum_worker.photo import understand

PARITY = json.loads(
    (Path(__file__).resolve().parent / "fixtures" / "siglip-parity.json").read_text()
)
CLASSES = {"people_posing", "people_working", "place", "object", "vehicle", "graphic"}


@pytest.fixture(scope="module")
def model() -> Iterator[understand.PhotoModel]:
    if not os.environ.get(understand.LOCK_ENV):
        if os.environ.get("STRATUM_PHOTO_MODEL_REQUIRED"):
            pytest.fail(f"{understand.LOCK_ENV} is not set, and the model is required here.")
        pytest.skip("No photo model here (the image and CI's photo-model job have one).")
    understand.installed.cache_clear()
    found = understand.installed()
    assert found is not None
    yield found
    understand.installed.cache_clear()


def test_the_model_is_the_one_the_lock_names(model: understand.PhotoModel) -> None:
    lock = json.loads(Path(os.environ[understand.LOCK_ENV]).read_text())
    assert model.id == lock["model"]
    assert 0.0 < model.line < 1.0


@pytest.mark.parametrize("row", PARITY["queries"], ids=lambda r: repr(r["text"][:24]))
def test_tokens_match_the_lab(model: understand.OnnxPhotoModel, row: dict) -> None:
    assert model.tokenizer.ids(row["text"]) == row["input_ids"]


def test_text_vectors_match_the_lab_on_this_cpu(model: understand.OnnxPhotoModel) -> None:
    reference = np.asarray([row["embedding"] for row in PARITY["queries"]], dtype=np.float32)
    reference /= np.linalg.norm(reference, axis=1, keepdims=True)
    # One at a time, as a tweak asks: a query's numbers never depend on other queries.
    ours = np.stack([model.embed_texts([row["text"]])[0] for row in PARITY["queries"]])
    assert np.allclose(np.linalg.norm(ours, axis=1), 1.0, atol=1e-3)
    assert float((ours * reference).sum(axis=1).min()) >= 0.999


def test_a_photo_is_one_vector_and_gets_a_type(model: understand.PhotoModel) -> None:
    pixels = np.random.default_rng(0).integers(0, 255, (300, 400, 3), dtype=np.uint8)
    vectors = model.embed_photos([Image.fromarray(pixels)])
    assert vectors.shape == (1, 768)
    assert abs(float(np.linalg.norm(vectors[0])) - 1.0) < 1e-3
    kind, sure = model.photo_types(vectors)[0]
    assert kind is None or kind in CLASSES
    assert 0.0 <= sure <= 1.0
