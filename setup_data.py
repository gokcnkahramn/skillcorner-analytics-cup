"""Data setup — for "out of the box" reproducibility.

This script automatically downloads all the raw data needed before the
analysis code can run (no manual browser downloads required):

1. Clones the SkillCorner/opendata repo into `data/opendata/` (including
   Git LFS — needed for the tracking `.jsonl` files).
2. Downloads the full body pose data for 2 matches from Hugging Face
   (~1.2GB zipped total, ~6.4GB unzipped) into
   `data/opendata/data/bodypose/raw/`.

Each step has a "skip if already done" check — it can be safely re-run
after an interruption.

Requirements: `git` and `git-lfs` must be installed (https://git-lfs.com).

Run:
    python setup_data.py
"""

from __future__ import annotations

import subprocess
import sys
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OPENDATA_DIR = ROOT / "data" / "opendata"
BODYPOSE_RAW_DIR = OPENDATA_DIR / "data" / "bodypose" / "raw"

OPENDATA_REPO_URL = "https://github.com/SkillCorner/opendata.git"
HF_BASE_URL = "https://huggingface.co/datasets/SkillCorner/opendata-bodypose/resolve/main"
BODYPOSE_MATCH_IDS = [1925299, 1996435]


def run(cmd: list[str], cwd: Path | None = None) -> None:
    print(f"  $ {' '.join(cmd)}")
    subprocess.run(cmd, cwd=cwd, check=True)


def clone_opendata() -> None:
    if OPENDATA_DIR.exists() and any(OPENDATA_DIR.iterdir()):
        print(f"[1/2] {OPENDATA_DIR} already exists, skipping clone.")
        return
    print(f"[1/2] Cloning {OPENDATA_REPO_URL} (~1-2min)...")
    OPENDATA_DIR.parent.mkdir(parents=True, exist_ok=True)
    run(["git", "clone", OPENDATA_REPO_URL, str(OPENDATA_DIR)])
    print("  Downloading Git LFS files (tracking) (~1-2min)...")
    run(["git", "lfs", "pull"], cwd=OPENDATA_DIR)


def _download_with_progress(url: str, dest: Path) -> None:
    def report(block_num, block_size, total_size):
        if total_size <= 0:
            return
        done = block_num * block_size
        pct = min(100, done * 100 // total_size)
        print(f"\r    {dest.name}: {pct}% ({done // 1_000_000}MB / {total_size // 1_000_000}MB)", end="")

    tmp = dest.with_suffix(dest.suffix + ".part")
    urllib.request.urlretrieve(url, tmp, reporthook=report)
    print()
    tmp.replace(dest)


def download_bodypose() -> None:
    BODYPOSE_RAW_DIR.mkdir(parents=True, exist_ok=True)
    for i, match_id in enumerate(BODYPOSE_MATCH_IDS, start=1):
        jsonl_path = BODYPOSE_RAW_DIR / f"{match_id}.jsonl"
        if jsonl_path.exists():
            print(f"[2/2] ({i}/{len(BODYPOSE_MATCH_IDS)}) {match_id}.jsonl already exists, skipping.")
            continue

        zip_path = BODYPOSE_RAW_DIR / f"{match_id}.jsonl.zip"
        if not zip_path.exists():
            print(f"[2/2] ({i}/{len(BODYPOSE_MATCH_IDS)}) Downloading body pose for {match_id} (~620-645MB)...")
            _download_with_progress(f"{HF_BASE_URL}/raw/{match_id}.jsonl.zip", zip_path)

        print(f"    Extracting {match_id}.jsonl.zip (~3.2GB)...")
        with zipfile.ZipFile(zip_path) as zf:
            zf.extractall(BODYPOSE_RAW_DIR)
        zip_path.unlink()  # delete the zip after extraction to free disk space
        print(f"    done: {jsonl_path}")


if __name__ == "__main__":
    print("=== Starting data setup ===\n")
    try:
        clone_opendata()
        download_bodypose()
    except subprocess.CalledProcessError as e:
        print(f"\nERROR: command failed ({e}). Check that git and git-lfs are installed "
              "(https://git-lfs.com).", file=sys.stderr)
        sys.exit(1)
    print("\n=== Data setup complete. You can now run `python run_pipeline.py`. ===")
