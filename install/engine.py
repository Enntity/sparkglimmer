# SPDX-License-Identifier: AGPL-3.0-only
"""Fetch and verify the pinned Atlas revision for SparkGlimmer."""

import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PIN = json.loads((HERE / "atlas-source.json").read_text())


def prepare(root: Path) -> None:
    def git(*args: str) -> str:
        return subprocess.check_output(["git", "-C", str(root), *args], text=True).strip()

    if not root.exists() or (root.is_dir() and not any(root.iterdir())):
        root.mkdir(parents=True, exist_ok=True)
        git("init", "-q")
        git("remote", "add", "origin", PIN["repository"])
        git("fetch", "--no-tags", "--depth=1", "origin", PIN["commit"])
        git("checkout", "--detach", PIN["commit"])
    elif (root / ".git").exists():
        if git("status", "--porcelain"):
            raise ValueError("Atlas contains local changes. Preserving checkout.")
        if git("remote", "get-url", "origin") != PIN["repository"]:
            raise ValueError("Atlas origin does not match the pinned repository.")
        if git("rev-parse", "HEAD") != PIN["commit"]:
            git("fetch", "--no-tags", "--depth=1", "origin", PIN["commit"])
            git("checkout", "--detach", PIN["commit"])
    if git("rev-parse", "HEAD") != PIN["commit"] or git("rev-parse", "HEAD^{tree}") != PIN["tree"]:
        raise ValueError("Wrong Atlas revision. Set ATLAS_SOURCE to an empty destination.")
    if git("status", "--porcelain"):
        raise ValueError("Atlas contains local changes. Preserving checkout.")
    print("Verified Atlas", PIN["commit"])


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--version":
        print(
            "SparkGlimmer",
            PIN["version"],
            "· Atlas",
            PIN["commit"],
            "· tree",
            PIN["tree"],
        )
    else:
        prepare(Path(sys.argv[1]).resolve())
