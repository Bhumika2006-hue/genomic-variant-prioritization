"""Publish a validated real conservation artifact to a private Hugging Face dataset repo.

The publisher refuses unverifiable artifacts, omits the large upstream BigWig
source file, and uploads only the derived Parquet, strict manifest, build report,
and provenance-rich dataset card. It does not activate inference or change any
model release metadata.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
import tempfile
from pathlib import Path

from huggingface_hub import HfApi

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPOSITORY_ROOT / "ml" / "scripts"))
from validate_conservation_artifact import sha256  # noqa: E402

sys.path.insert(0, str(REPOSITORY_ROOT / "services" / "inference"))
from conservation import validate_conservation_manifest  # noqa: E402

DATA_FILES = (
    "clinvar_grch38_phyloP100way.parquet",
    "conservation_manifest.json",
    "conservation_build_report.json",
)


def read_token(token_file: Path) -> str:
    content = token_file.read_text(encoding="utf-8")
    match = re.search(r"\bhf_[A-Za-z0-9]+\b", content)
    if not match:
        raise ValueError("Token file did not contain a Hugging Face access token.")
    return match.group(0)


def validate(artifact_directory: Path) -> tuple[object, dict]:
    manifest_path = artifact_directory / "conservation_manifest.json"
    parquet_path = artifact_directory / "clinvar_grch38_phyloP100way.parquet"
    report_path = artifact_directory / "conservation_build_report.json"
    if not all((artifact_directory / item).is_file() for item in DATA_FILES):
        raise ValueError("Artifact directory must contain the Parquet, strict manifest, and build report.")
    manifest = validate_conservation_manifest(json.loads(manifest_path.read_text(encoding="utf-8")))
    if sha256(parquet_path) != manifest.artifact_checksum_sha256:
        raise ValueError("Refusing publication because the Parquet checksum does not match the manifest.")
    report = json.loads(report_path.read_text(encoding="utf-8"))
    if report.get("clinvarSourceUrl") != "https://ftp.ncbi.nlm.nih.gov/pub/clinvar/tab_delimited/variant_summary.txt.gz":
        raise ValueError("Build report does not identify the expected ClinVar source.")
    if not isinstance(report.get("coordinatesOutsideBigWigBounds"), int):
        raise ValueError("Build report is missing deterministic bounds-exclusion accounting.")
    return manifest, report


def dataset_card(manifest: object, report: dict) -> str:
    return f"""---
pretty_name: Locus GRCh38 phyloP100way Conservation Artifact
tags:
- genomics
- variant-prioritization
- conservation
- research-only
---

# Locus GRCh38 phyloP100way Conservation Artifact

**Research-only, offline feature artifact.** This dataset is not a diagnostic product and does not independently support clinical decisions. It must remain behind Locus's mandatory expert-review workflow. Publication of this artifact does not activate it in the deployed sequence-only model release.

## Release identity

| Field | Value |
|---|---|
| Release ID | `{manifest.release_id}` |
| Genome build | `{manifest.genome_build}` |
| Coordinate system | `{manifest.coordinate_system}` |
| Score | `{manifest.score_name}` |
| Candidate rows | {manifest.total_candidate_variants:,} |
| Non-null scores | {manifest.scored_variants:,} |
| Out-of-bounds coordinates excluded | {report['coordinatesOutsideBigWigBounds']:,} |

## Provenance and integrity

The Parquet file has SHA-256 `{manifest.artifact_checksum_sha256}`. It was built from the UCSC GRCh38 phyloP100way BigWig at `{manifest.source_url}`, with source SHA-256 `{manifest.source_checksum_sha256}`, and eligible GRCh38 germline single-nucleotide ClinVar records from `{report['clinvarSourceUrl']}`. The build recorded {report['bigWigContigs']:,} BigWig contigs and was created at `{report['createdAt']}`.

UCSC states that Genome Browser data files and database tables are freely available for public and commercial use, while asking users to cite its publications and respect source-specific restrictions. ClinVar asks downstream redistributors to attribute ClinVar and warns against direct diagnostic use without review by a genetics professional. See the project source-assessment notes for authoritative links and the full decision-support limitation.

## Intended use and release gate

Use this artifact only through an offline, version-pinned lookup layer with validated GRCh38 coordinates. Do not make an inference-time request to UCSC or ClinVar. The artifact must not influence a probability or clinical interpretation until a separately versioned masked-fusion training, held-out evaluation, calibration, expert review, and governed `research_ready` release are complete.
"""


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("artifact_directory", type=Path)
    parser.add_argument("repo_id", help="Private dataset repository, for example Arko007/locus-grch38-phylop-conservation-artifact")
    parser.add_argument("--token-file", type=Path, required=True)
    args = parser.parse_args()

    manifest, report = validate(args.artifact_directory)
    token = read_token(args.token_file)
    api = HfApi(token=token)
    api.create_repo(repo_id=args.repo_id, repo_type="dataset", private=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="locus-conservation-publish-") as temporary_directory:
        staging = Path(temporary_directory)
        for name in DATA_FILES:
            shutil.copy2(args.artifact_directory / name, staging / name)
        card_path = staging / "README.md"
        card_path.write_text(dataset_card(manifest, report), encoding="utf-8")
        api.upload_file(
            path_or_fileobj=str(card_path),
            path_in_repo="README.md",
            repo_id=args.repo_id,
            repo_type="dataset",
            commit_message=f"Document {manifest.release_id} research-only conservation artifact",
        )
        api.upload_folder(
            folder_path=str(staging),
            path_in_repo=f"releases/{manifest.release_id}",
            repo_id=args.repo_id,
            repo_type="dataset",
            ignore_patterns=["README.md"],
            commit_message=f"Publish validated {manifest.release_id} conservation artifact",
        )
    print(json.dumps({"repoId": args.repo_id, "releaseId": manifest.release_id, "private": True}, indent=2))


if __name__ == "__main__":
    main()
