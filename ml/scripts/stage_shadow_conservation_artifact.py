"""Stage a validated private conservation release onto local storage before shadow startup.

This command is intentionally separate from FastAPI. It may use the private Hub
only before a shadow process starts; lookup code itself accepts local files only.
"""
from __future__ import annotations

import argparse
import os
import shutil
import sys
from pathlib import Path

from huggingface_hub import hf_hub_download

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPOSITORY_ROOT / "services" / "inference"))
from conservation import ConservationLookup  # noqa: E402


FILES = (
    "clinvar_grch38_phyloP100way.parquet",
    "conservation_manifest.json",
    "conservation_build_report.json",
)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo_id", help="Private Hugging Face dataset repository identifier")
    parser.add_argument("release_id", help="Pinned release identifier within the dataset repository")
    parser.add_argument("target_directory", type=Path, help="Local directory available before shadow process startup")
    args = parser.parse_args()

    token = os.getenv("HF_TOKEN")
    if not token:
        raise RuntimeError("HF_TOKEN is required only to stage the private artifact before shadow startup.")
    args.target_directory.mkdir(parents=True, exist_ok=True)
    for name in FILES:
        downloaded = hf_hub_download(
            repo_id=args.repo_id,
            repo_type="dataset",
            filename=f"releases/{args.release_id}/{name}",
            token=token,
        )
        shutil.copy2(downloaded, args.target_directory / name)
    lookup = ConservationLookup.from_directory(args.target_directory)
    if lookup.manifest.release_id != args.release_id:
        raise RuntimeError("Staged artifact release ID does not match the requested pinned release.")
    print(f"Staged validated local conservation artifact {lookup.manifest.release_id} at {args.target_directory}")


if __name__ == "__main__":
    main()
