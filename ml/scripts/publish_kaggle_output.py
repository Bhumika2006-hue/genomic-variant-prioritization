"""Validate and publish a downloaded Kaggle output directory to private Hugging Face repos."""
from __future__ import annotations

import argparse
import os
from pathlib import Path

from huggingface_hub import HfApi

from locus_ml.release import ReleaseManifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--model-repo", required=True)
    parser.add_argument("--dataset-repo", required=True)
    args = parser.parse_args()
    token = os.environ.get("HF_TOKEN")
    if not token:
        raise SystemExit("HF_TOKEN must be provided by the secure local environment.")
    output = args.output_dir.resolve()
    manifest_path = output / "manifest.json"
    required = [manifest_path, output / "clinvar_germline_missense.parquet", output / "dataset_provenance.json", output / "training_metrics.json", output / "checkpoints"]
    missing = [str(path) for path in required if not path.exists()]
    if missing:
        raise SystemExit(f"Incomplete Kaggle output; missing {missing}")
    manifest = ReleaseManifest.model_validate_json(manifest_path.read_text())
    manifest.assert_release_ready()
    api = HfApi(token=token)
    api.create_repo(repo_id=args.model_repo, repo_type="model", private=True, exist_ok=True)
    api.create_repo(repo_id=args.dataset_repo, repo_type="dataset", private=True, exist_ok=True)
    release_path = f"releases/{manifest.release_id}"
    api.upload_folder(repo_id=args.model_repo, repo_type="model", folder_path=str(output), path_in_repo=release_path, commit_message=f"Publish Kaggle output model release {manifest.release_id}", ignore_patterns=["clinvar_germline_missense.parquet"])
    api.upload_file(path_or_fileobj=str(output / "clinvar_germline_missense.parquet"), path_in_repo=f"{release_path}/clinvar_germline_missense.parquet", repo_id=args.dataset_repo, repo_type="dataset", commit_message=f"Publish Kaggle output data release {manifest.release_id}")
    for filename in ("dataset_provenance.json", "feature_config.json", "manifest.json"):
        api.upload_file(path_or_fileobj=str(output / filename), path_in_repo=f"{release_path}/{filename}", repo_id=args.dataset_repo, repo_type="dataset", commit_message=f"Publish provenance for {manifest.release_id}")
    print(f"Published {manifest.release_id} to {args.model_repo} and {args.dataset_repo}")


if __name__ == "__main__":
    main()
