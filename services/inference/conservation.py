"""Offline conservation artifact contracts and deterministic abstention handling.

This module deliberately does not call public endpoints at inference time. A real
conservation release must be built offline, pinned, validated, and loaded through
the governed release workflow before scores can become available.
"""
from __future__ import annotations

from typing import Literal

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
