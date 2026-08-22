"""Verify an expected immutable release directory using the user-scoped Hugging Face token."""
from __future__ import annotations

import argparse
import os

from huggingface_hub import HfApi


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-id", required=True)
    parser.add_argument("--repo-type", choices=("model", "dataset"), required=True)
    parser.add_argument("--release-id", required=True)
    parser.add_argument("--expected", action="append", required=True)
    parser.add_argument("--list", action="store_true")
    args = parser.parse_args()
    token = os.environ["HF_TOKEN"]
    api = HfApi(token=token)
    files = set(api.list_repo_files(repo_id=args.repo_id, repo_type=args.repo_type))
    prefix = f"releases/{args.release_id}/"
    if args.list:
        print("\n".join(sorted(files)))
        return
    required = {prefix + name for name in args.expected}
    missing = sorted(required - files)
    if missing:
        raise SystemExit(f"Release verification failed; missing {missing}")
    print(f"Verified {args.repo_type} {args.repo_id}: {len([item for item in files if item.startswith(prefix)])} release files")


if __name__ == "__main__":
    main()
