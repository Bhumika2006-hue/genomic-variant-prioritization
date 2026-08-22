import os
from fastapi.testclient import TestClient


def test_health_refuses_to_report_ready_without_a_pinned_release(monkeypatch):
    monkeypatch.delenv("HF_MODEL_REPO_ID", raising=False)
    monkeypatch.delenv("HF_MODEL_REVISION", raising=False)
    monkeypatch.delenv("DATASET_RELEASE_ID", raising=False)
    import app
    app.release_metadata.cache_clear()
    response = TestClient(app.app).get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "not_ready"


def test_internal_inference_requires_a_signed_request(monkeypatch):
    monkeypatch.setenv("ORCHESTRATOR_TO_INFERENCE_SECRET", "x" * 32)
    import app
    response = TestClient(app.app).post("/internal/v1/infer", json={})
    assert response.status_code == 401


def test_sequence_baseline_result_declares_all_unreleased_modalities_as_missing(monkeypatch):
    import app

    monkeypatch.setenv("HF_MODEL_REPO_ID", "owner/research-model")
    monkeypatch.setenv("HF_MODEL_REVISION", "immutable-revision")
    monkeypatch.setenv("HF_MODEL_RELEASE_PATH", "releases/test")
    monkeypatch.setenv("DATASET_RELEASE_ID", "test-dataset")
    app.release_metadata.cache_clear()
    model = app.SequenceOnlyBaseline()
    monkeypatch.setattr(app, "load_sequence_baseline", lambda: (model, 1.0))
    output = app.score_variant(app.Variant(gene="GENE", transcript="NM_000001.1", protein_position=42, reference_amino_acid="R", alternate_amino_acid="W"), model, 1.0, app.release_metadata())
    assert output["modalities"]["inferencePath"] == "sequence_only"
    assert output["missingModalities"] == ["structure", "conservation", "phenotype"]
    assert output["ddg"]["estimate"] is None
    assert output["uncertainty"]["calibratedInterval"] is None


def test_analysis_dispatch_uses_hmac_signed_internal_route(monkeypatch):
    import hashlib
    import hmac
    import json
    import app

    secret = "s" * 32
    monkeypatch.setenv("ORCHESTRATOR_TO_INFERENCE_SECRET", secret)
    payload = app.AnalysisPayload(
        contractVersion="1.0",
        workspaceId="workspace-1",
        caseId="case-1",
        idempotencyKey="idempotency-123",
        variants=[app.Variant(gene="GENE", transcript="NM_000001.1", proteinPosition=42, referenceAminoAcid="R", alternateAminoAcid="W")],
        hpoTerms=["HP:0001250"],
    )
    captured = {}

    class FakeResponse:
        def raise_for_status(self):
            return None

        def json(self):
            return {"contractVersion": "1.0", "rankedVariants": []}

    def fake_post(url, *, content, headers, timeout):
        captured.update({"url": url, "content": content, "headers": headers, "timeout": timeout})
        return FakeResponse()

    monkeypatch.setattr(app.httpx, "post", fake_post)
    result = app.dispatch_signed_inference("workspace-1", "analysis-1", payload)
    timestamp = captured["headers"]["X-Request-Timestamp"]
    expected = hmac.new(secret.encode(), f"{timestamp}.{captured['content']}".encode(), hashlib.sha256).hexdigest()
    body = json.loads(captured["content"])
    assert captured["url"].endswith("/internal/v1/infer")
    assert captured["headers"]["X-Request-Signature"] == expected
    assert body["analysisId"] == "analysis-1"
    assert result["contractVersion"] == "1.0"


def test_audit_metadata_is_allowlisted_and_redacted():
    import app

    output = app.redact_metadata({"variantCount": 2, "hpoTermCount": 4, "firebaseToken": "secret", "rawSequence": "sensitive"})
    assert output == {"variantCount": 2, "hpoTermCount": 4}


def test_retention_policy_deletes_only_expired_cases():
    from datetime import datetime, timedelta, timezone
    import app

    evaluated_at = datetime(2026, 8, 23, tzinfo=timezone.utc)
    cases = [
        {"id": "expired", "createdAt": evaluated_at - timedelta(days=31), "retentionDays": 30},
        {"id": "active", "createdAt": evaluated_at - timedelta(days=29), "retentionDays": 30},
        {"id": "missing-timestamp", "retentionDays": 1},
    ]
    assert app.retention_expired_case_ids(cases, evaluated_at) == ["expired"]
