"""Validate a retained Locus GRCh38 phyloP100way conservation artifact.

This tool validates the strict manifest contract, the local Parquet checksum and
coverage figures, and the coordinate-oriented schema. It intentionally does not
invent, repair, or impute any conservation scores.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import pandas as pd

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPOSITORY_ROOT / "services" / "inference"))
from conservation import validate_conservation_manifest  # noqa: E402


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("artifact_directory", type=Path)
    args = parser.parse_args()

    manifest_path = args.artifact_directory / "conservation_manifest.json"
    parquet_path = args.artifact_directory / "clinvar_grch38_phyloP100way.parquet"
    manifest = validate_conservation_manifest(json.loads(manifest_path.read_text(encoding="utf-8")))

    actual_checksum = sha256(parquet_path)
    if actual_checksum != manifest.artifact_checksum_sha256:
        raise ValueError("Parquet SHA-256 does not match conservation_manifest.json.")

    frame = pd.read_parquet(parquet_path)
    required_columns = {"clinvarVariationId", "gene", "chromosome", "position", "phyloP100way"}
    missing_columns = required_columns - set(frame.columns)
    if missing_columns:
        raise ValueError(f"Artifact is missing required columns: {sorted(missing_columns)}")
    if len(frame) != manifest.total_candidate_variants:
        raise ValueError("Parquet row count does not match totalCandidateVariants.")
    if int(frame["phyloP100way"].notna().sum()) != manifest.scored_variants:
        raise ValueError("Parquet non-null score count does not match scoredVariants.")
    if (pd.to_numeric(frame["position"], errors="coerce") < 1).any():
        raise ValueError("Artifact contains a non-positive genomic position.")
    allowed_chromosomes = {str(item) for item in range(1, 23)} | {"X", "Y", "MT"}
    unexpected_chromosomes = set(frame["chromosome"].astype(str).unique()) - allowed_chromosomes
    if unexpected_chromosomes:
        raise ValueError(f"Artifact contains unexpected chromosomes: {sorted(unexpected_chromosomes)}")

    print(
        json.dumps(
            {
                "releaseId": manifest.release_id,
                "genomeBuild": manifest.genome_build,
                "scoreName": manifest.score_name,
                "sourceUrl": str(manifest.source_url),
                "sourceChecksumSha256": manifest.source_checksum_sha256,
                "artifactChecksumSha256": actual_checksum,
                "rows": len(frame),
                "scoredRows": int(frame["phyloP100way"].notna().sum()),
                "columns": list(frame.columns),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
