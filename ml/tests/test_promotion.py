import pytest

from locus_ml.promotion import ExpertReviewRecord, GovernedPromotionDecision, REQUIRED_ATTESTATIONS


def review_payload() -> dict:
    return {
        "releaseId": "shadow-release-123",
        "reviewerReference": "external-review-123",
        "reviewerRole": "qualified_genetics_professional",
        "independenceAttested": True,
        "reviewedAt": "2026-08-23T00:00:00+00:00",
        "decision": "approved_for_research_ready_consideration",
        "attestations": sorted(REQUIRED_ATTESTATIONS),
        "limitations": "Research decision support only; this record does not authorize diagnosis, treatment, or autonomous clinical action.",
        "evidenceReferences": ["manifest", "metrics", "calibration", "leakage"],
    }


def test_promotion_record_requires_complete_independent_expert_evidence_and_never_activates():
    record = GovernedPromotionDecision.model_validate(
        {
            "releaseId": "shadow-release-123",
            "lifecycleBefore": "shadow",
            "lifecycleAfter": "research_ready",
            "decisionReference": "governance-decision-123",
            "decidedAt": "2026-08-23T01:00:00+00:00",
            "expertReview": review_payload(),
            "activationPerformed": False,
            "rationale": "Independent review of the retained evidence supports consideration only; deployment requires a separate controlled configuration change.",
        }
    )
    record.assert_valid_decision()
    assert record.activation_performed is False


def test_promotion_record_rejects_missing_required_review_attestation():
    payload = review_payload()
    payload["attestations"] = payload["attestations"][:-1]
    with pytest.raises(ValueError):
        ExpertReviewRecord.model_validate(payload).assert_complete()


def test_research_ready_decision_rejects_non_approval():
    payload = review_payload()
    payload["decision"] = "requires_more_evidence"
    record = GovernedPromotionDecision.model_validate(
        {
            "releaseId": "shadow-release-123",
            "lifecycleBefore": "shadow",
            "lifecycleAfter": "research_ready",
            "decisionReference": "governance-decision-123",
            "decidedAt": "2026-08-23T01:00:00+00:00",
            "expertReview": payload,
            "activationPerformed": False,
            "rationale": "A record cannot request research-ready consideration without explicit qualified approval.",
        }
    )
    with pytest.raises(ValueError, match="qualified expert approval"):
        record.assert_valid_decision()
