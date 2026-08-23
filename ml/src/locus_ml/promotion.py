"""Human-governed review and promotion records for a non-activatable shadow release."""
from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


REQUIRED_ATTESTATIONS = {
    "held_out_evaluation_reviewed",
    "calibration_reviewed",
    "leakage_report_reviewed",
    "provenance_reviewed",
    "clinical_scope_limitations_reviewed",
    "private_artifact_verification_reviewed",
}


class ExpertReviewRecord(BaseModel):
    """A signed-off review record supplied by a qualified independent human reviewer."""

    model_config = ConfigDict(extra="forbid", populate_by_name=True)
    release_id: str = Field(alias="releaseId", min_length=8)
    reviewer_reference: str = Field(alias="reviewerReference", min_length=8)
    reviewer_role: Literal["qualified_genetics_professional"] = Field(alias="reviewerRole")
    independence_attested: Literal[True] = Field(alias="independenceAttested")
    reviewed_at: datetime = Field(alias="reviewedAt")
    decision: Literal["approved_for_research_ready_consideration", "requires_more_evidence", "rejected"]
    attestations: list[str] = Field(min_length=len(REQUIRED_ATTESTATIONS))
    limitations: str = Field(min_length=32, max_length=4000)
    evidence_references: list[str] = Field(alias="evidenceReferences", min_length=4)

    @field_validator("reviewed_at")
    @classmethod
    def reviewed_at_must_be_timezone_aware(cls, value: datetime) -> datetime:
        if value.tzinfo is None:
            raise ValueError("expert review timestamps must be timezone-aware")
        return value

    def assert_complete(self) -> None:
        missing = REQUIRED_ATTESTATIONS - set(self.attestations)
        if missing:
            raise ValueError(f"expert review is missing mandatory attestations: {sorted(missing)}")


class GovernedPromotionDecision(BaseModel):
    """A decision record; it is not a deployment instruction or activation mechanism."""

    model_config = ConfigDict(extra="forbid", populate_by_name=True)
    release_id: str = Field(alias="releaseId", min_length=8)
    lifecycle_before: Literal["shadow"] = Field(alias="lifecycleBefore")
    lifecycle_after: Literal["research_ready", "shadow", "revoked"] = Field(alias="lifecycleAfter")
    decision_reference: str = Field(alias="decisionReference", min_length=8)
    decided_at: datetime = Field(alias="decidedAt")
    expert_review: ExpertReviewRecord = Field(alias="expertReview")
    activation_performed: Literal[False] = Field(alias="activationPerformed")
    rationale: str = Field(min_length=32, max_length=4000)

    @field_validator("decided_at")
    @classmethod
    def decided_at_must_be_timezone_aware(cls, value: datetime) -> datetime:
        if value.tzinfo is None:
            raise ValueError("promotion decision timestamps must be timezone-aware")
        return value

    def assert_valid_decision(self) -> None:
        if self.release_id != self.expert_review.release_id:
            raise ValueError("promotion decision and expert review must reference the same release")
        self.expert_review.assert_complete()
        if self.lifecycle_after == "research_ready" and self.expert_review.decision != "approved_for_research_ready_consideration":
            raise ValueError("research_ready consideration requires an explicit qualified expert approval")

