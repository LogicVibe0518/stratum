"""M17b: infra/models - the photo model's lock, its committed files and the fetcher.

No network: downloads are replaced by bytes in memory.

What a reviewer should be able to repeat back:
- the committed settings.json and types.json are the files the lock names, and the
  settings are for the lock's model (a change to either without the lock fails here);
- every file is checked after it lands, and a wrong one is deleted and fails loudly;
- only https addresses are fetched; a file already there with the right hash is kept.
"""

from __future__ import annotations

import hashlib
import importlib.util
import io
import json
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[3]
MODELS = ROOT / "infra" / "models"


def _fetch_module() -> ModuleType:
    spec = importlib.util.spec_from_file_location("stratum_fetch", MODELS / "fetch.py")
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


fetch = _fetch_module()


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def test_the_committed_files_are_the_ones_the_lock_names() -> None:
    lock = json.loads((MODELS / "siglip.lock.json").read_text())
    for name in lock["committed"]:
        assert fetch.sha256(MODELS / "siglip" / name) == lock["files"][name], name
    settings = json.loads((MODELS / "siglip" / "settings.json").read_text())
    assert settings["model"] == lock["model"]
    assert lock["download"].startswith("https://")
    assert set(lock["files"]) >= {"image.onnx", "text.onnx", "spiece.model", "settings.json"}


def _lock(tmp_path: Path, files: dict[str, bytes], committed: list[str]) -> Path:
    lock = {
        "model": "test",
        "download": "https://example.invalid/release/",
        "committed": committed,
        "files": {name: _sha(data) for name, data in files.items()},
    }
    path = tmp_path / "lock.json"
    path.write_text(json.dumps(lock))
    return path


def _serve(monkeypatch: pytest.MonkeyPatch, files: dict[str, bytes], seen: list[str]) -> None:
    def urlopen(url: str, timeout: float) -> Any:
        seen.append(url)
        return io.BytesIO(files[url.rsplit("/", 1)[1]])

    monkeypatch.setattr(fetch.urllib.request, "urlopen", urlopen)


def test_downloads_and_copies_then_checks_every_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    committed = (MODELS / "siglip" / "settings.json").read_bytes()
    big = {"image.onnx": b"image bytes", "text.onnx": b"text bytes"}
    lock = _lock(tmp_path, {**big, "settings.json": committed}, ["settings.json"])
    seen: list[str] = []
    _serve(monkeypatch, big, seen)
    out = tmp_path / "siglip"
    report = fetch.fetch(out, lock)
    assert (out / "image.onnx").read_bytes() == b"image bytes"
    assert (out / "settings.json").read_bytes() == committed
    assert sorted(seen) == [
        "https://example.invalid/release/image.onnx",
        "https://example.invalid/release/text.onnx",
    ]
    assert all("checked" in line for line in report)
    # Run again: nothing is downloaded twice.
    seen.clear()
    assert all("already here" in line for line in fetch.fetch(out, lock))
    assert seen == []


def test_a_wrong_download_is_deleted_and_fails(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    lock = _lock(tmp_path, {"image.onnx": b"the right bytes"}, [])
    _serve(monkeypatch, {"image.onnx": b"something else"}, [])
    out = tmp_path / "siglip"
    with pytest.raises(SystemExit, match=r"image\.onnx is not the file"):
        fetch.fetch(out, lock)
    assert not (out / "image.onnx").exists()


def test_only_https_is_fetched(tmp_path: Path) -> None:
    with pytest.raises(SystemExit, match="https"):
        fetch.download("http://example.invalid/image.onnx", tmp_path / "image.onnx")
