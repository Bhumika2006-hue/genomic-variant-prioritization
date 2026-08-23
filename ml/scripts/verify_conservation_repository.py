"""Verify the published private conservation release is complete on Hugging Face."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from huggingface_hub import HfApi

from publish_conservation_artifact import read_token


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo_id")
    parser.add_argument("release_id")
    parser.add_argument("--token-file", type=Path, required=True)
    args = parser.parse_args()

    api = HfApi(token=read_token(args.token_file))
    info = api.repo_info(args.repo_id, repo_type="dataset")
    expected = {
        "README.md",
        f"releases/{args.release_id}/clinvar_grch38_phyloP100way.parquet",
        f"releases/{args.release_id}/conservation_manifest.json",
        f"releases/{args.release_id}/conservation_build_report.json",
    }
    files = set(api.list_repo_files(args.repo_id, repo_type="dataset"))
    missing = expected - files
    if missing:
        raise ValueError(f"Published dataset repository is missing files: {sorted(missing)}")
    print(json.dumps({"repoId": args.repo_id, "private": info.private, "files": sorted(expected)}, indent=2))


if __name__ == "__main__":
    main()
