"""Strict contracts for non-activatable conservation-fusion research releases."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ShadowArtifact(BaseModel):
    model_config = ConfigDict(extra="forbid")
    path: str = Field(min_length=1)
    sha256: str = Field(pattern=r"^[a-f0-9]{64}$")

    @field_validator("path")
    @classmethod
    def path_must_be_a_safe_file_name(cls, value: str) -> str:
        if Path(value).name != value or value in {".", ".."}:
            raise ValueError("shadow artifacts must be top-level file names")
        return value


class ShadowFusionManifest(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)
    release_id: str = Field(alias="releaseId", min_length=8)
    created_at: datetime = Field(alias="createdAt")
    architecture: Literal["sequence_phylop100way_masked_mlp_shadow_v1"]
    lifecycle_state: Literal["shadow"] = Field(alias="lifecycleState")
    release_mode: Literal["research_only_conservation_shadow"] = Field(alias="releaseMode")
    clinical_use: Literal[False] = Field(alias="clinicalUse")
    conservation_artifact_release: str = Field(alias="conservationArtifactRelease", min_length=8)
    split_protocol: str = Field(alias="splitProtocol", min_length=8)
    random_seeds: list[int] = Field(alias="randomSeeds", min_length=1)
    artifacts: list[ShadowArtifact] = Field(min_length=8)

    @field_validator("created_at")
    @classmethod
    def timestamp_must_be_timezone_aware(cls, value: datetime) -> datetime:
        if value.tzinfo is None:
            raise ValueError("shadow release timestamps must be timezone-aware")
        return value

    def assert_shadow_only(self) -> None:
        if "gene" not in self.split_protocol.lower() or "held" not in self.split_protocol.lower():
            raise ValueError("shadow fusion release requires a gene-held-out split declaration")
        required = {
            "fusion_checkpoint.pt",
            "sequence_ablation_checkpoint.pt",
            "fusion_calibration.json",
            "sequence_ablation_calibration.json",
            "feature_config.json",
            "training_metrics.json",
            "leakage_report.json",
            "promotion_gate.json",
        }
        observed = {artifact.path for artifact in self.artifacts}
        missing = required - observed
        if missing:
            raise ValueError(f"shadow fusion manifest is missing required artifacts: {sorted(missing)}")


class ShadowPromotionGate(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)
    lifecycle_state: Literal["shadow"] = Field(alias="lifecycleState")
    approval: dict[str, Literal["pending_expert_review"]]
    clinical_use: Literal["prohibited"] = Field(alias="clinicalUse")
    activation_allowed: Literal[False] = Field(alias="activationAllowed")
    required_before_promotion: list[str] = Field(alias="requiredBeforePromotion", min_length=4)


class ShadowTrainingMetrics(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)
    auroc: float = Field(ge=0, le=1)
    auprc: float = Field(ge=0, le=1)
    brier_score: float = Field(alias="brierScore", ge=0, le=1)
    expected_calibration_error: float = Field(alias="expectedCalibrationError", ge=0, le=1)
    held_out_rows: int = Field(alias="heldOutRows", ge=1)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def validate_shadow_fusion_output(output: Path) -> ShadowFusionManifest:
    """Validate a completed real Kaggle shadow release before any private publication."""
    output = output.resolve()
    manifest_path = output / "manifest.json"
    if not manifest_path.is_file():
        raise ValueError("shadow fusion output is missing manifest.json")
    manifest = ShadowFusionManifest.model_validate_json(manifest_path.read_text(encoding="utf-8"))
    manifest.assert_shadow_only()

    required_files = {
        "clinvar_germline_missense_with_phyloP.parquet",
        "conservation_source_manifest.json",
        "dataset_provenance.json",
        "feature_config.json",
        "fusion_calibration.json",
        "sequence_ablation_calibration.json",
        "fusion_checkpoint.pt",
        "sequence_ablation_checkpoint.pt",
        "leakage_report.json",
        "promotion_gate.json",
        "runtime_metadata.json",
        "training_metrics.json",
        "checkpoints",
    }
    missing = [name for name in sorted(required_files) if not (output / name).exists()]
    if missing:
        raise ValueError(f"shadow fusion output is incomplete: {missing}")
    if len(list((output / "checkpoints").glob("fusion-epoch-*.pt"))) != 10 or len(list((output / "checkpoints").glob("sequence-ablation-epoch-*.pt"))) != 10:
        raise ValueError("shadow fusion output must retain all ten epochs for both fusion and ablation models")

    for artifact in manifest.artifacts:
        artifact_path = output / artifact.path
        if not artifact_path.is_file() or sha256(artifact_path) != artifact.sha256:
            raise ValueError(f"shadow fusion artifact checksum mismatch: {artifact.path}")

    promotion_gate = ShadowPromotionGate.model_validate_json((output / "promotion_gate.json").read_text(encoding="utf-8"))
    if promotion_gate.approval.get("state") != "pending_expert_review":
        raise ValueError("shadow fusion promotion gate must require pending expert review")

    feature_config = json.loads((output / "feature_config.json").read_text(encoding="utf-8"))
    if feature_config.get("clinicalUse") != "prohibited" or feature_config.get("inferencePath") != "shadow_only":
        raise ValueError("shadow fusion feature configuration must prohibit clinical use and active inference")
    if feature_config.get("conservationArtifactRelease") != manifest.conservation_artifact_release:
        raise ValueError("shadow fusion feature configuration is not pinned to its manifest conservation artifact")

    conservation_manifest = json.loads((output / "conservation_source_manifest.json").read_text(encoding="utf-8"))
    if conservation_manifest.get("releaseId") != manifest.conservation_artifact_release:
        raise ValueError("shadow fusion conservation source manifest does not match the pinned release")

    leakage = json.loads((output / "leakage_report.json").read_text(encoding="utf-8"))
    if any(leakage.get(key) != 0 for key in ("geneOverlapTrainHeldOut", "variantIdOverlapTrainHeldOut", "residueKeyOverlapTrainHeldOut")):
        raise ValueError("shadow fusion output failed required train-held-out leakage checks")

    metrics = json.loads((output / "training_metrics.json").read_text(encoding="utf-8"))
    if metrics.get("clinicalUse") != "prohibited":
        raise ValueError("shadow fusion metrics must declare clinical use prohibited")
    ShadowTrainingMetrics.model_validate(metrics["fusionHeldOut"])
    ShadowTrainingMetrics.model_validate(metrics["sequenceAblationHeldOut"])
    return manifest
