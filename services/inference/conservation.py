"""Offline conservation artifact contracts and deterministic abstention handling.

This module deliberately does not call public endpoints at inference time. A real
conservation release must be built offline, pinned, validated, and loaded through
the governed release workflow before scores can become available.
"""
from __future__ import annotations

import hashlib
import json
import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Literal

import numpy as np
import pandas as pd
from pydantic import BaseModel, ConfigDict, Field, HttpUrl


class ConservationArtifactManifest(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    schema_version: Literal["1.0"] = Field(alias="schemaVersion")
    release_id: str = Field(alias="releaseId", min_length=1)
    genome_build: Literal["GRCh38"] = Field(alias="genomeBuild")
    score_name: Literal["phyloP100way"] = Field(alias="scoreName")
    source_url: HttpUrl = Field(alias="sourceUrl")
    source_checksum_sha256: str = Field(alias="sourceChecksumSha256", pattern=r"^[a-f0-9]{64}$")
    artifact_checksum_sha256: str = Field(alias="artifactChecksumSha256", pattern=r"^[a-f0-9]{64}$")
    coordinate_system: Literal["GRCh38_1_based"] = Field(alias="coordinateSystem")
    total_candidate_variants: int = Field(alias="totalCandidateVariants", ge=0)
    scored_variants: int = Field(alias="scoredVariants", ge=0)


def validate_conservation_manifest(value: dict) -> ConservationArtifactManifest:
    manifest = ConservationArtifactManifest.model_validate(value)
    if manifest.scored_variants > manifest.total_candidate_variants:
        raise ValueError("Conservation artifact scoredVariants cannot exceed totalCandidateVariants.")
    return manifest


def conservation_abstention(*, genome_build: str | None, chromosome: str | None, position: int | None, artifact: ConservationArtifactManifest | None) -> dict[str, str]:
    if not chromosome or position is None:
        return {"state": "missing_coordinates", "reason": "Validated chromosome and genomic position are required for offline conservation lookup."}
    if artifact is None:
        return {"state": "unreleased", "reason": "No research-ready conservation artifact is configured for this model release."}
    if genome_build != artifact.genome_build:
        return {"state": "build_mismatch", "reason": f"The submitted genome build does not match the pinned {artifact.genome_build} conservation artifact."}
    return {"state": "available_for_lookup", "reason": "A compatible pinned conservation artifact may be queried offline."}


class ConservationLookupError(RuntimeError):
    """Raised when a pinned local conservation artifact is incomplete or inconsistent."""


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


@dataclass(frozen=True)
class ConservationLookup:
    """Deterministic in-memory coordinate index for a validated local artifact only."""

    manifest: ConservationArtifactManifest
    positions_by_chromosome: dict[str, np.ndarray]
    scores_by_chromosome: dict[str, np.ndarray]

    @classmethod
    def from_directory(cls, artifact_directory: Path) -> "ConservationLookup":
        manifest_path = artifact_directory / "conservation_manifest.json"
        parquet_path = artifact_directory / "clinvar_grch38_phyloP100way.parquet"
        report_path = artifact_directory / "conservation_build_report.json"
        if not manifest_path.is_file() or not parquet_path.is_file() or not report_path.is_file():
            raise ConservationLookupError("The local conservation artifact must contain a manifest, Parquet file, and build report.")
        manifest = validate_conservation_manifest(json.loads(manifest_path.read_text(encoding="utf-8")))
        if _sha256(parquet_path) != manifest.artifact_checksum_sha256:
            raise ConservationLookupError("The local conservation Parquet checksum does not match its pinned manifest.")
        report = json.loads(report_path.read_text(encoding="utf-8"))
        if not isinstance(report.get("coordinatesOutsideBigWigBounds"), int):
            raise ConservationLookupError("The local conservation build report does not contain bounds-exclusion accounting.")

        frame = pd.read_parquet(parquet_path, columns=["chromosome", "position", "phyloP100way"])
        expected_columns = {"chromosome", "position", "phyloP100way"}
        if set(frame.columns) != expected_columns:
            raise ConservationLookupError("The local conservation Parquet does not have the required coordinate-score schema.")
        frame["chromosome"] = frame["chromosome"].astype(str)
        frame["position"] = pd.to_numeric(frame["position"], errors="coerce")
        frame["phyloP100way"] = pd.to_numeric(frame["phyloP100way"], errors="coerce")
        frame = frame.dropna(subset=["chromosome", "position", "phyloP100way"])
        frame = frame[frame["position"] >= 1].copy()
        frame["position"] = frame["position"].astype(np.int64)
        if int(len(frame)) != manifest.scored_variants:
            raise ConservationLookupError("The local conservation Parquet score coverage does not match its pinned manifest.")

        positions_by_chromosome: dict[str, np.ndarray] = {}
        scores_by_chromosome: dict[str, np.ndarray] = {}
        for chromosome, chromosome_frame in frame.groupby("chromosome", sort=True):
            ordered = chromosome_frame.sort_values(["position", "phyloP100way"])
            duplicate_scores = ordered.groupby("position", sort=False)["phyloP100way"].nunique(dropna=False)
            if (duplicate_scores > 1).any():
                raise ConservationLookupError(f"The artifact contains conflicting phyloP scores at one or more {chromosome} coordinates.")
            unique = ordered.drop_duplicates(subset=["position"], keep="first")
            positions_by_chromosome[chromosome] = unique["position"].to_numpy(dtype=np.int64)
            scores_by_chromosome[chromosome] = unique["phyloP100way"].to_numpy(dtype=np.float64)
        return cls(manifest=manifest, positions_by_chromosome=positions_by_chromosome, scores_by_chromosome=scores_by_chromosome)

    def lookup(self, chromosome: str, position: int) -> float | None:
        positions = self.positions_by_chromosome.get(chromosome)
        scores = self.scores_by_chromosome.get(chromosome)
        if positions is None or scores is None or position < 1:
            return None
        index = int(np.searchsorted(positions, position))
        if index >= len(positions) or int(positions[index]) != position:
            return None
        return float(scores[index])


def shadow_lookup_enabled() -> bool:
    return os.getenv("CONSERVATION_SHADOW_ENABLED", "false").strip().lower() in {"1", "true", "yes"}


@lru_cache
def load_shadow_conservation_lookup() -> ConservationLookup:
    if not shadow_lookup_enabled():
        raise ConservationLookupError("Conservation lookup is disabled outside an explicit shadow research candidate.")
    if os.getenv("CONSERVATION_SHADOW_RELEASE_MODE", "").strip() != "shadow":
        raise ConservationLookupError("Conservation lookup requires an explicit shadow release mode and cannot activate a protected release.")
    configured_directory = os.getenv("CONSERVATION_ARTIFACT_DIRECTORY", "").strip()
    if not configured_directory:
        raise ConservationLookupError("CONSERVATION_ARTIFACT_DIRECTORY is required for shadow conservation lookup.")
    lookup = ConservationLookup.from_directory(Path(configured_directory))
    configured_release_id = os.getenv("CONSERVATION_ARTIFACT_RELEASE_ID", "").strip()
    if configured_release_id and configured_release_id != lookup.manifest.release_id:
        raise ConservationLookupError("The local conservation artifact release ID does not match the pinned shadow configuration.")
    return lookup


def shadow_conservation_observation(*, genome_build: str | None, chromosome: str | None, position: int | None) -> dict[str, str | float | None]:
    """Return an observational score only for an explicitly configured shadow candidate.

    This function deliberately has no dependency on the active scoring function. The
    return value records that the score cannot influence the baseline probability.
    """
    if not shadow_lookup_enabled():
        return {"state": "disabled", "score": None, "reason": "Conservation lookup is disabled for the active sequence-only baseline.", "probabilityInput": "none"}
    if not chromosome or position is None:
        return {"state": "missing_coordinates", "score": None, "reason": "Validated chromosome and genomic position are required for shadow conservation lookup.", "probabilityInput": "none"}
    lookup = load_shadow_conservation_lookup()
    if genome_build != lookup.manifest.genome_build:
        return {"state": "build_mismatch", "score": None, "reason": f"The submitted genome build does not match the pinned {lookup.manifest.genome_build} conservation artifact.", "probabilityInput": "none", "artifactReleaseId": lookup.manifest.release_id}
    score = lookup.lookup(chromosome, position)
    if score is None:
        return {"state": "not_found", "score": None, "reason": "No phyloP value is available at the submitted coordinate in the pinned artifact.", "probabilityInput": "none", "artifactReleaseId": lookup.manifest.release_id}
    return {"state": "available", "score": score, "reason": "Offline phyloP shadow observation; not used in the pathogenicity probability.", "probabilityInput": "none", "artifactReleaseId": lookup.manifest.release_id}
