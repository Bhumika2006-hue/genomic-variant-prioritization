import hashlib
import hmac
import json
import os
import time
from functools import lru_cache
from typing import Literal
from fastapi import FastAPI, Header, HTTPException, Request
from huggingface_hub import hf_hub_download
import numpy as np
from pydantic import BaseModel, ConfigDict, Field
import torch
from torch import nn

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
    release_path = os.getenv("HF_MODEL_RELEASE_PATH")
    if not release or not repository or not dataset_release or not release_path:
        raise RuntimeError("A pinned HF_MODEL_REPO_ID, HF_MODEL_REVISION, HF_MODEL_RELEASE_PATH, and DATASET_RELEASE_ID are required before inference can start.")
    return {"repository": repository, "revision": release, "releasePath": release_path.strip("/"), "modelRelease": f"{repository}@{release}:{release_path}", "datasetRelease": dataset_release, "normalizationVersion": os.getenv("NORMALIZATION_VERSION", "1.0")}


class SequenceOnlyBaseline(nn.Module):
    """Architecture fixed to the released Kaggle research baseline checkpoint."""

    def __init__(self) -> None:
        super().__init__()
        self.layers = nn.Sequential(nn.Linear(41, 128), nn.GELU(), nn.Dropout(0.15), nn.Linear(128, 1))

    def forward(self, values: torch.Tensor) -> torch.Tensor:
        return self.layers(values).squeeze(-1)


@lru_cache
def load_sequence_baseline() -> tuple[SequenceOnlyBaseline, float]:
    metadata = release_metadata()
    checkpoint = hf_hub_download(repo_id=metadata["repository"], filename=f"{metadata['releasePath']}/checkpoint.pt", revision=metadata["revision"], token=os.getenv("HF_TOKEN"))
    calibration = hf_hub_download(repo_id=metadata["repository"], filename=f"{metadata['releasePath']}/calibration.json", revision=metadata["revision"], token=os.getenv("HF_TOKEN"))
    state = torch.load(checkpoint, map_location="cpu", weights_only=True)
    if state.get("architecture") != "sequence_only_mlp_v1":
        raise RuntimeError("The pinned checkpoint architecture is not supported by this release loader.")
    model = SequenceOnlyBaseline()
    model.load_state_dict(state["state_dict"], strict=True)
    model.eval()
    temperature = float(json.loads(open(calibration, encoding="utf-8").read())["temperature"])
    if not 0.25 <= temperature <= 4.0:
        raise RuntimeError("The pinned calibration temperature is outside accepted bounds.")
    return model, temperature


def encode_variant(variant: Variant) -> tuple[torch.Tensor, bool]:
    amino_acids = "ACDEFGHIKLMNPQRSTVWY"
    reference = variant.reference_amino_acid.upper()
    alternate = variant.alternate_amino_acid.upper()
    if reference not in amino_acids or alternate not in amino_acids or reference == alternate:
        raise HTTPException(status_code=422, detail="Only canonical, non-identical germline missense residue substitutions are accepted.")
    features = np.zeros(41, dtype=np.float32)
    features[amino_acids.index(reference)] = 1.0
    features[20 + amino_acids.index(alternate)] = 1.0
    features[40] = min(variant.protein_position, 5000) / 5000
    return torch.from_numpy(features).unsqueeze(0), variant.protein_position > 5000


def variant_key(variant: Variant) -> str:
    return f"{variant.gene}:{variant.transcript}:p.{variant.reference_amino_acid.upper()}{variant.protein_position}{variant.alternate_amino_acid.upper()}"


def score_variant(variant: Variant, model: SequenceOnlyBaseline, temperature: float, metadata: dict) -> dict:
    features, position_out_of_domain = encode_variant(variant)
    with torch.inference_mode():
        logit = float(model(features).item())
    probability = float(torch.sigmoid(torch.tensor(logit / temperature)).item())
    return {
        "variantKey": variant_key(variant),
        "gene": variant.gene,
        "pathogenicityProbability": probability,
        "uncertainty": {
            "epistemic": None,
            "aleatoric": None,
            "ood": position_out_of_domain,
            "calibratedInterval": None,
            "limitation": "This pinned research baseline applies temperature scaling but does not estimate per-variant uncertainty intervals.",
        },
        "ddg": {"estimate": None, "interval": None},
        "modeOfAction": [],
        "modalities": {"structure": "missing", "conservation": "missing", "phenotype": "missing", "inferencePath": "sequence_only"},
        "missingModalities": ["structure", "conservation", "phenotype"],
        "evidence": [
            {"label": "Released model coverage", "value": "Amino-acid substitution and capped protein position only", "direction": "limits"},
            {"label": "Phenotype concordance", "value": "Not modeled by this release", "direction": "limits"},
            {"label": "Structural and conservation evidence", "value": "Not released with this baseline", "direction": "limits"},
            {"label": "Calibration", "value": "Temperature scaling on a gene-held-out validation split", "direction": "neutral"},
        ],
        "attribution": [],
        "counterfactuals": [],
        "provenance": {"modelRelease": metadata["modelRelease"], "datasetRelease": metadata["datasetRelease"], "normalizationVersion": metadata["normalizationVersion"], "generatedAt": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "releaseMode": "research_only_sequence_baseline"},
    }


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
        metadata = release_metadata()
        load_sequence_baseline()
        return {"status": "ready", "service": "multimodal-inference", "releaseMode": "research_only_sequence_baseline", **metadata}
    except Exception as exc:
        return {"status": "not_ready", "service": "multimodal-inference", "reason": str(exc)}


@app.post("/internal/v1/infer")
async def infer(request: Request, x_request_timestamp: str | None = Header(default=None), x_request_signature: str | None = Header(default=None)) -> dict:
    raw_body = await request.body()
    verify_signature(raw_body, x_request_timestamp, x_request_signature)
    try:
        internal_request = InternalRequest.model_validate_json(raw_body)
        metadata = release_metadata()
        model, temperature = load_sequence_baseline()
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Inference is unavailable until a validated model release is pinned.") from exc
    ranked = sorted((score_variant(variant, model, temperature, metadata) for variant in internal_request.payload.variants), key=lambda item: item["pathogenicityProbability"], reverse=True)
    return {"contractVersion": "1.0", "analysisId": internal_request.analysisId, "modelRelease": metadata["modelRelease"], "datasetRelease": metadata["datasetRelease"], "expertReviewRequired": True, "rankedVariants": ranked}
