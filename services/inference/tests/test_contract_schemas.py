import hashlib
import hmac
import json
import time
from pathlib import Path

from fastapi.testclient import TestClient
from jsonschema import Draft202012Validator


ROOT = Path(__file__).resolve().parents[3]
REQUEST_SCHEMA = json.loads((ROOT / "packages/contracts/analysis-request.schema.json").read_text(encoding="utf-8"))
RESULT_SCHEMA = json.loads((ROOT / "packages/contracts/inference-result.schema.json").read_text(encoding="utf-8"))


def test_published_analysis_request_and_inference_result_contracts(monkeypatch):
    import app

    request_payload = {
        "contractVersion": "1.0",
        "workspaceId": "workspace-contract-test",
        "caseId": "case-contract-test",
        "idempotencyKey": "contract-test-key-0001",
        "variants": [{"gene": "BRCA1", "transcript": "NM_007294.4", "proteinPosition": 42, "referenceAminoAcid": "R", "alternateAminoAcid": "W", "genomeBuild": "GRCh38"}],
        "hpoTerms": ["HP:0001250"],
    }
    Draft202012Validator(REQUEST_SCHEMA).validate(request_payload)

    monkeypatch.setenv("ORCHESTRATOR_TO_INFERENCE_SECRET", "contract-secret" * 3)
    monkeypatch.setenv("HF_MODEL_REPO_ID", "owner/model")
    monkeypatch.setenv("HF_MODEL_REVISION", "immutable-revision")
    monkeypatch.setenv("HF_MODEL_RELEASE_PATH", "releases/contract")
    monkeypatch.setenv("DATASET_RELEASE_ID", "contract-dataset")
    app.release_metadata.cache_clear()
    monkeypatch.setattr(app, "load_sequence_baseline", lambda: (app.SequenceOnlyBaseline(), 1.0))

    internal_payload = {"workspaceId": request_payload["workspaceId"], "analysisId": "analysis-contract-test", "payload": request_payload}
    raw_body = json.dumps(internal_payload, separators=(",", ":"))
    timestamp = str(int(time.time()))
    signature = hmac.new(("contract-secret" * 3).encode(), f"{timestamp}.{raw_body}".encode(), hashlib.sha256).hexdigest()
    response = TestClient(app.app).post("/internal/v1/infer", content=raw_body, headers={"Content-Type": "application/json", "X-Request-Timestamp": timestamp, "X-Request-Signature": signature})
    assert response.status_code == 200, response.text
    result = response.json()
    Draft202012Validator(RESULT_SCHEMA).validate(result)
    assert result["expertReviewRequired"] is True
    assert result["rankedVariants"][0]["missingModalities"] == ["structure", "conservation", "phenotype"]
