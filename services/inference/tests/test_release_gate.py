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
