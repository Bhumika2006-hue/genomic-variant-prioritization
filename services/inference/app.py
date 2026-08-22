import hashlib
import hmac
import json
import os
import time
from functools import lru_cache
from typing import Literal
from fastapi import FastAPI, Header, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field

app = FastAPI(title="Locus Multimodal Inference", version="1.0.0", docs_url=None, redoc_url=None)


class Variant(BaseModel):
    model_config = ConfigDict(extra="forbid")
    gene: str
    transcript: str
    protein_position: int = Field(ge=1)
    reference_amino_acid: str
    alternate_amino_acid: str


class AnalysisPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    contract_version: Literal["1.0"]
    workspace_id: str
    case_id: str
    idempotency_key: str
    variants: list[Variant] = Field(min_length=1, max_length=500)
    hpo_terms: list[str] = Field(max_length=250)


class InternalRequest(BaseModel):
    workspaceId: str
    analysisId: str
    payload: AnalysisPayload


@lru_cache
def release_metadata() -> dict:
    release = os.getenv("HF_MODEL_REVISION")
    repository = os.getenv("HF_MODEL_REPO_ID")
    dataset_release = os.getenv("DATASET_RELEASE_ID")
    if not release or not repository or not dataset_release:
        raise RuntimeError("A pinned HF_MODEL_REPO_ID, HF_MODEL_REVISION, and DATASET_RELEASE_ID are required before inference can start.")
    return {"modelRelease": f"{repository}@{release}", "datasetRelease": dataset_release, "normalizationVersion": os.getenv("NORMALIZATION_VERSION", "1.0")}


def verify_signature(raw_body: bytes, timestamp: str | None, signature: str | None) -> None:
    secret = os.getenv("ORCHESTRATOR_TO_INFERENCE_SECRET")
    if not secret or not timestamp or not signature:
        raise HTTPException(status_code=401, detail="A signed internal request is required.")
    try:
        request_time = int(timestamp)
    except ValueError as exc:
        raise HTTPException(status_code=401, detail="The internal request timestamp is invalid.") from exc
    if abs(time.time() - request_time) > 300:
        raise HTTPException(status_code=401, detail="The internal request has expired.")
    expected = hmac.new(secret.encode(), f"{timestamp}.{raw_body.decode()}".encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, signature):
        raise HTTPException(status_code=401, detail="The internal request signature was not accepted.")


@app.get("/health")
def health() -> dict:
    try:
        return {"status": "ready", "service": "multimodal-inference", **release_metadata()}
    except RuntimeError as exc:
        return {"status": "not_ready", "service": "multimodal-inference", "reason": str(exc)}


@app.post("/internal/v1/infer")
async def infer(request: Request, x_request_timestamp: str | None = Header(default=None), x_request_signature: str | None = Header(default=None)) -> dict:
    raw_body = await request.body()
    verify_signature(raw_body, x_request_timestamp, x_request_signature)
    try:
        internal_request = InternalRequest.model_validate_json(raw_body)
        metadata = release_metadata()
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Inference is unavailable until a validated model release is pinned.") from exc

    # The deployed release loader is intentionally a hard gate: this service must never invent scores or use unversioned weights.
    raise HTTPException(status_code=503, detail="The pinned model artifact loader has not been released. Publish a validated Hugging Face release manifest before enabling inference.")

