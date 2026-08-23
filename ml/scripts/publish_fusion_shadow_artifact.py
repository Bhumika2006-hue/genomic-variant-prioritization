"""Privately publish a checksum-validated non-activatable fusion shadow release."""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from huggingface_hub import HfApi

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPOSITORY_ROOT / "ml" / "src"))
from locus_ml.shadow_release import validate_shadow_fusion_output  # noqa: E402


def assert_private_repo(api: HfApi, repo_id: str, repo_type: str) -> None:
    details = api.repo_info(repo_id=repo_id, repo_type=repo_type)
    if not getattr(details, "private", False):
        raise RuntimeError(f"Refusing to upload research-only shadow artifacts to non-private {repo_type} repository {repo_id}.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--model-repo", required=True)
    parser.add_argument("--dataset-repo", required=True)
    args = parser.parse_args()
    token = os.getenv("HF_TOKEN")
    if not token:
        raise SystemExit("HF_TOKEN must be supplied only by the secure local environment.")

    output = args.output_dir.resolve()
    manifest = validate_shadow_fusion_output(output)
    api = HfApi(token=token)
    api.create_repo(repo_id=args.model_repo, repo_type="model", private=True, exist_ok=True)
    api.create_repo(repo_id=args.dataset_repo, repo_type="dataset", private=True, exist_ok=True)
    assert_private_repo(api, args.model_repo, "model")
    assert_private_repo(api, args.dataset_repo, "dataset")
    release_path = f"releases/{manifest.release_id}"

    api.upload_folder(
        repo_id=args.model_repo,
        repo_type="model",
        folder_path=str(output),
        path_in_repo=release_path,
        ignore_patterns=["clinvar_germline_missense_with_phyloP.parquet"],
        commit_message=f"Publish non-activatable Kaggle fusion shadow release {manifest.release_id}",
    )
    for filename in (
        "clinvar_germline_missense_with_phyloP.parquet",
        "dataset_provenance.json",
        "conservation_source_manifest.json",
        "feature_config.json",
        "training_metrics.json",
        "leakage_report.json",
        "promotion_gate.json",
        "manifest.json",
    ):
        api.upload_file(
            path_or_fileobj=str(output / filename),
            path_in_repo=f"{release_path}/{filename}",
            repo_id=args.dataset_repo,
            repo_type="dataset",
            commit_message=f"Publish retained shadow fusion evidence {manifest.release_id}",
        )
    print(f"Published private, non-activatable shadow release {manifest.release_id} to {args.model_repo} and {args.dataset_repo}")


if __name__ == "__main__":
    main()
