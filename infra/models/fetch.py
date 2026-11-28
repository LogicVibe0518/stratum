"""Put the photo model (M17b) in a folder, every file checked against the lock.

    python infra/models/fetch.py <folder>

The two small files (settings.json, types.json) are committed next to this script; the
three big ones (about 300 MB) are downloaded from the lock's release. Every file must
match its SHA-256 in `siglip.lock.json`, or nothing is kept and the command fails: the
image build stops here instead of shipping a model nobody checked.

Standard library only: it runs in the image build before any dependency is installed.
A file already in the folder with the right hash is not downloaded again.
"""

from __future__ import annotations

import hashlib
import json
import shutil
import sys
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOCK = HERE / "siglip.lock.json"
COMMITTED = HERE / "siglip"
TRIES = 3


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def download(url: str, target: Path) -> None:
    if not url.startswith("https://"):
        raise SystemExit(f"Refusing to download over anything but https: {url}")
    partial = target.with_suffix(target.suffix + ".part")
    for attempt in range(1, TRIES + 1):
        try:
            # The URL is the lock's own https release address, checked above.
            with (
                urllib.request.urlopen(url, timeout=120) as response,  # noqa: S310
                partial.open("wb") as handle,
            ):
                shutil.copyfileobj(response, handle, 1 << 20)
            partial.replace(target)
            return
        except OSError as error:
            partial.unlink(missing_ok=True)
            if attempt == TRIES:
                raise SystemExit(f"Could not download {url}: {error}") from error
            time.sleep(5 * attempt)


def fetch(folder: Path, lock_path: Path = LOCK) -> list[str]:
    """Fill `folder` with every file the lock names; returns what it did per file."""
    lock = json.loads(lock_path.read_text())
    files: dict[str, str] = lock["files"]
    committed = set(lock.get("committed", []))
    folder.mkdir(parents=True, exist_ok=True)
    done = []
    for name, expected in files.items():
        target = folder / name
        if target.is_file() and sha256(target) == expected:
            done.append(f"{name}: already here")
            continue
        if name in committed:
            shutil.copyfile(COMMITTED / name, target)
            how = "copied"
        else:
            download(lock["download"] + name, target)
            how = "downloaded"
        found = sha256(target)
        if found != expected:
            target.unlink()
            raise SystemExit(
                f"{name} is not the file the lock names (SHA-256 {found[:12]}..., "
                f"expected {expected[:12]}...). Nothing was kept."
            )
        done.append(f"{name}: {how}, {target.stat().st_size / 1e6:.1f} MB, checked")
    return done


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("usage: python infra/models/fetch.py <folder>")
    for line in fetch(Path(sys.argv[1])):
        print(line)


if __name__ == "__main__":
    main()
