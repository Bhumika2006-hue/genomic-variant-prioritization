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

