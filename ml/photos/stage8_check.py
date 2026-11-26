"""Stage 8: the shipped model, measured with Stratum's own serving code (M17b).

    uv run python ml/photos/stage8_check.py <model folder> onnx/parity.json

The model folder is what the image gets (`python infra/models/fetch.py <folder>`). Uses
`stratum_worker.photo.understand` exactly as a tweak does: photos in batches of 8, each
query on its own. Prints parity against the lab's PyTorch reference, R@1 and MRR on
cases.jsonl, the search line (geometric middle of the cheapest range, cost = asks + 3 x
wrong swaps) and the held-out result (line chosen on two clients, tested on the third).
"""

from __future__ import annotations

import hashlib
import json
import math
import sys
from pathlib import Path

import numpy as np
from photolab import load_cases, photos_of
from PIL import Image
from stratum_worker.photo import understand

WRONG_SWAP = 3  # a wrong photo costs three needless questions


def _model(folder: Path) -> understand.OnnxPhotoModel:
    settings = json.loads((folder / "settings.json").read_text())
    names = ["image.onnx", "text.onnx", "spiece.model", "settings.json", "types.json"]
    files = {name: hashlib.sha256((folder / name).read_bytes()).hexdigest() for name in names}
    return understand.OnnxPhotoModel(folder, {"model": settings["model"], "files": files})


def _parity(model: understand.OnnxPhotoModel, parity: dict) -> tuple[float, float]:
    def unit(values: list[float]) -> np.ndarray:
        vector = np.asarray(values, dtype=np.float32)
        return vector / np.linalg.norm(vector)

    text = min(
        float(model.embed_texts([row["text"]])[0] @ unit(row["embedding"]))
        for row in parity["queries"]
    )
    photo = 1.0
    for row in parity["photos"]:
        client = row["file"].split("/")[0]
        path = next(p for p in photos_of(client) if p.name == Path(row["file"]).name)
        with Image.open(path) as image:
            image.load()
            vector = model.embed_photos([image.copy()])[0]
        photo = min(photo, float(vector @ unit(row["embedding"])))
    return text, photo


def _outcome(row: dict, line: float) -> str:
    acts = row["confidence"] >= line
    if row["want"]:
        return "right" if acts and row["rank"] == 1 else ("wrong" if acts else "ask")
    return "wrong" if acts else "right"


def _cost(rows: list[dict], line: float) -> int:
    outcomes = [_outcome(row, line) for row in rows]
    return outcomes.count("ask") + WRONG_SWAP * outcomes.count("wrong")


def _line(rows: list[dict]) -> float:
    confidences = sorted({row["confidence"] for row in rows})
    candidates = [0.0, *confidences, 1.0 + 1e-9]
    cheapest = min(_cost(rows, line) for line in candidates)
    top = min(line for line in candidates if _cost(rows, line) == cheapest)
    below = max([0.0, *(c for c in confidences if c < top)])
    return math.sqrt(below * top) if below > 0 else top / 2


def main() -> None:
    folder, parity_path = Path(sys.argv[1]), Path(sys.argv[2])
    model = _model(folder)
    text, photo = _parity(model, json.loads(parity_path.read_text()))
    print(f"worst cosine vs PyTorch: text {text:.5f}, photos {photo:.5f}")

    cases = load_cases()
    library = {}
    for client in sorted({case.client for case in cases}):
        paths = photos_of(client)
        images = []
        for path in paths:
            with Image.open(path) as image:
                image.load()
                images.append(image.copy())
        library[client] = ([p.name for p in paths], model.embed_photos(images))
    rows = []
    for case in cases:
        names, vectors = library[case.client]
        cosines = vectors @ model.embed_query(case.query)
        order = np.argsort(-cosines, kind="stable")
        rank = next((i + 1 for i, k in enumerate(order) if names[k] in case.want), None)
        confidence = float(model.probability(cosines)[order[0]])
        rows.append(
            {"client": case.client, "want": bool(case.want), "rank": rank, "confidence": confidence}
        )
    ranked = [row for row in rows if row["want"]]
    recall = np.mean([row["rank"] == 1 for row in ranked])
    mrr = np.mean([1 / row["rank"] for row in ranked])
    print(f"R@1 {recall:.3f}  MRR {mrr:.3f}  line {_line(rows):.6f}")
    held = {"right": 0, "ask": 0, "wrong": 0}
    for client in sorted(library):
        line = _line([row for row in rows if row["client"] != client])
        for row in rows:
            if row["client"] == client:
                held[_outcome(row, line)] += 1
    print(f"held out (one client at a time): {held}")


if __name__ == "__main__":
    main()
