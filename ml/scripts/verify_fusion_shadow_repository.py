"""Verify private Hugging Face publication of a non-activatable fusion shadow release."""
from __future__ import annotations

import argparse
import os

from huggingface_hub import HfApi


def verify(api: HfApi, repo_id: str, repo_type: str, release_id: str, expected: set[str]) -> None:
    details = api.repo_info(repo_id=repo_id, repo_type=repo_type)
    if not getattr(details, "private", False):
        raise RuntimeError(f"{repo_type} repository is not private")
    files = set(api.list_repo_files(repo_id=repo_id, repo_type=repo_type))
    required = {f"releases/{release_id}/{filename}" for filename in expected}
    missing = required - files
    if missing:
        raise RuntimeError(f"{repo_type} repository is missing retained shadow release files: {sorted(missing)}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-repo", required=True)
    parser.add_argument("--dataset-repo", required=True)
    parser.add_argument("--release-id", required=True)
    args = parser.parse_args()
    token = os.getenv("HF_TOKEN")
    if not token:
        raise SystemExit("HF_TOKEN must be supplied only by the secure local environment.")
    api = HfApi(token=token)
    verify(api, args.model_repo, "model", args.release_id, {"manifest.json", "promotion_gate.json", "fusion_checkpoint.pt", "sequence_ablation_checkpoint.pt", "fusion_calibration.json", "sequence_ablation_calibration.json", "training_metrics.json", "leakage_report.json", "checkpoints/fusion-epoch-01.pt", "checkpoints/fusion-epoch-10.pt", "checkpoints/sequence-ablation-epoch-01.pt", "checkpoints/sequence-ablation-epoch-10.pt"})
    verify(api, args.dataset_repo, "dataset", args.release_id, {"manifest.json", "promotion_gate.json", "clinvar_germline_missense_with_phyloP.parquet", "dataset_provenance.json", "conservation_source_manifest.json", "training_metrics.json", "leakage_report.json"})
    print(f"Verified private non-activatable fusion shadow release {args.release_id}")


if __name__ == "__main__":
    main()
