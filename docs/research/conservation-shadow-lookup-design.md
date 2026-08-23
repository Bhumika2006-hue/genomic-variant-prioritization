# Conservation Shadow Lookup Design

## Scope and release boundary

The validated GRCh38 phyloP100way Parquet artifact is a **research-only, offline lookup source**. It must never be queried from UCSC, ClinVar, or any other public endpoint during a protected analysis. The deployed `research_only_sequence_baseline` remains the sole active release, retains `conservation: unreleased`, and continues to return an explicit `unreleased` conservation abstention.

| Component | Baseline release | Shadow/research candidate |
|---|---|---|
| Artifact availability | Not configured or read | Locally mounted, checksum-validated private artifact only |
| Lookup output | Explicit abstention | Coordinate-level score or explicit lookup miss |
| Probability input | Sequence features only | Sequence features only; score is observational evidence only |
| Release eligibility | `research_ready` sequence baseline | `shadow` only; never eligible for protected activation |
| Required before promotion | Not applicable | Masked-fusion training, held-out evaluation, calibration, expert review, and governed approval |

## Local artifact contract

The lookup loader accepts a directory containing `conservation_manifest.json`, `conservation_build_report.json`, and `clinvar_grch38_phyloP100way.parquet`. It validates the strict manifest, verifies the Parquet SHA-256, checks the required coordinate columns, and creates deterministic chromosome-local sorted arrays. A query uses binary search over `GRCh38_1_based` genomic positions. Multiple ClinVar rows at the same coordinate are permitted only when their phyloP values agree.

The loader is disabled unless an explicit shadow-only configuration enables it. It is intentionally separate from the sequence-baseline scorer. Loading takes place from a local filesystem path, not through a request-time Hugging Face or source-data call. The private Hugging Face dataset is the release registry and distribution source; a future shadow deployment may stage the already validated release into the Space filesystem before process startup.

`ml/scripts/stage_shadow_conservation_artifact.py` is the only supported staging utility. It requires a private Hub token before a shadow process starts, downloads the three retained release files, validates their checksum and coverage through the same local loader, and then exits. The FastAPI service does not call this utility and does not download an artifact during analysis or observation.

## Missingness and audit semantics

The lookup reports one of `disabled`, `missing_coordinates`, `build_mismatch`, `not_found`, or `available`. Its response includes the pinned artifact release identifier and explicitly states that the returned value is **not used in the pathogenicity probability**. A future protected interface must write a redacted audit event before exposing shadow evidence to an authorized reviewer.

## Source and safety record

The published release identifier is `clinvar-grch38-phylop100way-20260823-055932`. The source checksum, output checksum, coverage, licensing, attribution, and clinical-decision-support limits are recorded in the source assessment.[1] The score is derived from UCSC phyloP and ClinVar coordinate data; it is not a diagnosis and does not satisfy the missing model-training and validation gates.[1]

## Reference

[1] [Conservation modality source assessment](./conservation-source-assessment.md)
