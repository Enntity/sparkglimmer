# SPDX-License-Identifier: AGPL-3.0-only
"""Download each pinned Muse Glimmer checkpoint object once and verify it."""

import argparse
import hashlib
import json
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
PIN = json.loads((HERE / "checkpoints.json").read_text())


def verify(path: Path, digest: str, size: int) -> None:
    if path.stat().st_size != size:
        raise ValueError(f"Size mismatch for {path.name}: {path.stat().st_size} != {size}")
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(8 << 20), b""):
            h.update(block)
    if h.hexdigest() != digest:
        raise ValueError(f"Checksum mismatch for {path.name}. Preserving file for inspection.")


def fetch(root: Path, check: bool) -> None:
    root.mkdir(parents=True, exist_ok=True)
    for name, meta in PIN["files"].items():
        path = root / name
        if path.exists() or check:
            verify(path, meta["sha256"], meta["size"])
        else:
            temp = root / (name + ".partial")
            subprocess.run(
                [
                    "curl",
                    "--fail",
                    "--location",
                    "--retry",
                    "5",
                    "--continue-at",
                    "-",
                    "--output",
                    str(temp),
                    f"https://huggingface.co/{PIN['repo']}/resolve/{PIN['revision']}/{name}",
                ],
                check=True,
            )
            verify(temp, meta["sha256"], meta["size"])
            temp.rename(path)
        print("Verified", name, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    fetch(args.root, args.check)
