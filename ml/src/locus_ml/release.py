from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
from pydantic import BaseModel, ConfigDict, Field, field_validator


class Artifact(BaseModel):
    model_config = ConfigDict(extra="forbid")
    path: str
    sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    kind: str


class Metrics(BaseModel):
    model_config = ConfigDict(extra="forbid")
    auroc: float = Field(ge=0, le=1)
    auprc: float = Field(ge=0, le=1)
    expected_calibration_error: float = Field(ge=0, le=1)
    brier_score: float = Field(ge=0, le=1)


class ReleaseManifest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    release_id: str = Field(min_length=8)
    created_at: datetime
    git_revision: str = Field(min_length=7)
    dataset_release: str
    split_protocol: str
    calibration_method: str
    random_seeds: list[int] = Field(min_length=1)
    hyperparameters: dict[str, str | int | float | bool]
    metrics: Metrics
    artifacts: list[Artifact] = Field(min_length=3)
    compatible_contract_version: str = "1.0"

    @field_validator("created_at")
    @classmethod
    def timestamp_must_be_timezone_aware(cls, timestamp: datetime) -> datetime:
        if timestamp.tzinfo is None:
            raise ValueError("release timestamps must be timezone-aware")
        return timestamp

    @classmethod
    def from_artifacts(cls, *, release_id: str, git_revision: str, dataset_release: str, split_protocol: str, calibration_method: str, random_seeds: list[int], hyperparameters: dict, metrics: Metrics, artifact_paths: list[tuple[str, str]]) -> "ReleaseManifest":
        artifacts: list[Artifact] = []
        for path, kind in artifact_paths:
            digest = sha256(Path(path).read_bytes()).hexdigest()
            artifacts.append(Artifact(path=Path(path).name, kind=kind, sha256=digest))
        return cls(release_id=release_id, created_at=datetime.now(timezone.utc), git_revision=git_revision, dataset_release=dataset_release, split_protocol=split_protocol, calibration_method=calibration_method, random_seeds=random_seeds, hyperparameters=hyperparameters, metrics=metrics, artifacts=artifacts)

    def assert_release_ready(self) -> None:
        if "gene" not in self.split_protocol.lower() and "family" not in self.split_protocol.lower():
            raise ValueError("release manifest requires gene-held-out or family-held-out evaluation")
        kinds = {artifact.kind for artifact in self.artifacts}
        required = {"checkpoint", "calibration", "feature_config"}
        if not required.issubset(kinds):
            raise ValueError(f"release manifest is missing artifacts: {sorted(required - kinds)}")

