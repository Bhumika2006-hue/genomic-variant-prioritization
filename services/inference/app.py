from __future__ import annotations

from __future__ import annotations

import hashlib
import hmac
import json
import os
import re
import secrets
import time
from datetime import datetime, timedelta, timezone

import httpx
from functools import lru_cache
from typing import Literal

import numpy as np
from fastapi import BackgroundTasks, Depends, FastAPI, Header, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from firebase_admin import _apps, auth, credentials, firestore, initialize_app
from huggingface_hub import hf_hub_download
from pydantic import BaseModel, ConfigDict, Field
try:
    import torch
    from torch import nn
except ModuleNotFoundError:
    torch = None  # type: ignore[assignment]

    class _MissingTorchModule:
        def __init__(self, *_args: object, **_kwargs: object) -> None:
            raise RuntimeError("Torch is required to load or run the sequence-baseline model. Install the pinned inference requirements before serving this artifact.")

    class _MissingTorchNamespace:
        Module = _MissingTorchModule

    nn = _MissingTorchNamespace()  # type: ignore[assignment]

from conservation import conservation_abstention, shadow_conservation_observation, shadow_lookup_enabled

app = FastAPI(title="Locus Secure Variant Workspace", version="1.2.0", docs_url=None, redoc_url=None)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in os.getenv("CORS_ORIGINS", "").split(",") if origin.strip()],
    allow_credentials=False,
    allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-Locus-Id-Token"],
)

NAMESPACE = "variant-prioritization"
ROOT = "locus"
RELEASE_STATES = {"draft", "shadow", "research_ready", "retired", "revoked"}
WORKSPACE_ROLES = {"owner", "admin", "analyst", "reviewer"}
CONTACT_RATE_LIMIT_WINDOW_SECONDS = 300
CONTACT_RATE_LIMIT_MAX_REQUESTS = 3
_contact_request_windows: dict[str, list[float]] = {}


class Principal(BaseModel):
    uid: str
    email: str | None = None
    display_name: str | None = None


class Variant(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)
    gene: str = Field(min_length=1, max_length=64)
    transcript: str = Field(min_length=1, max_length=64)
    protein_position: int = Field(alias="proteinPosition", ge=1, le=100000)
    reference_amino_acid: str = Field(alias="referenceAminoAcid", min_length=1, max_length=1)
    alternate_amino_acid: str = Field(alias="alternateAminoAcid", min_length=1, max_length=1)
    genome_build: Literal["GRCh37", "GRCh38"] | None = Field(default=None, alias="genomeBuild")
    chromosome: str | None = Field(default=None, pattern=r"^(?:[1-9]|1[0-9]|2[0-2]|X|Y|MT)$")
    position: int | None = Field(default=None, ge=1, le=3_000_000_000)


class AnalysisPayload(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)
    contract_version: Literal["1.0"] = Field(alias="contractVersion")
    workspace_id: str = Field(alias="workspaceId", min_length=1, max_length=128)
    case_id: str = Field(alias="caseId", min_length=1, max_length=128)
    idempotency_key: str = Field(alias="idempotencyKey", min_length=8, max_length=256)
    variants: list[Variant] = Field(min_length=1, max_length=500)
    hpo_terms: list[str] = Field(alias="hpoTerms", max_length=250)


class CreateWorkspace(BaseModel):
    name: str = Field(min_length=2, max_length=120)


class CreateCase(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    description: str | None = Field(default=None, max_length=2000)
    retention_days: int = Field(alias="retentionDays", ge=1, le=3650)


class CreateReviewerInvitation(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)
    email: str = Field(min_length=5, max_length=254)
    expires_in_days: int = Field(default=14, alias="expiresInDays", ge=1, le=30)
    role: Literal["reviewer"] = "reviewer"


class RedeemReviewerInvitation(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)
    code: str = Field(min_length=24, max_length=256)


class OrganizationContactRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    organization: str = Field(min_length=2, max_length=160)
    name: str = Field(min_length=2, max_length=120)
    email: str = Field(min_length=5, max_length=254)
    message: str = Field(min_length=20, max_length=2000)
    consent: Literal[True]


class ContactRequestStatusUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: Literal["reviewed", "archived"]


class InternalRequest(BaseModel):
    workspaceId: str
    analysisId: str
    payload: AnalysisPayload


class ShadowConservationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)
    variant: Variant


@lru_cache
def firebase_client():
    project_id = os.getenv("FIREBASE_PROJECT_ID") or os.getenv("VITE_FIREBASE_PROJECT_ID")
    if not project_id:
        raise RuntimeError("FIREBASE_PROJECT_ID is required for the authenticated backend.")
    if _apps:
        return firestore.client(database_id=firestore_database_id())
    raw_credentials = os.getenv("FIREBASE_ADMIN_CREDENTIALS_JSON")
    if not raw_credentials:
        raise RuntimeError("FIREBASE_ADMIN_CREDENTIALS_JSON is required for the authenticated backend.")
    initialize_app(credentials.Certificate(json.loads(raw_credentials)), {"projectId": project_id})
    return firestore.client(database_id=firestore_database_id())


def firestore_database_id() -> str:
    return os.getenv("FIRESTORE_DATABASE_ID", "default").strip() or "default"


def firebase_runtime_fingerprint() -> dict:
    configured_project_id = os.getenv("FIREBASE_PROJECT_ID") or os.getenv("VITE_FIREBASE_PROJECT_ID")
    raw_credentials = os.getenv("FIREBASE_ADMIN_CREDENTIALS_JSON", "")
    try:
        parsed_credentials = json.loads(raw_credentials) if raw_credentials else {}
    except json.JSONDecodeError:
        parsed_credentials = {}
    client_email = str(parsed_credentials.get("client_email", ""))
    return {
        "configuredProjectId": configured_project_id,
        "firestoreDatabaseId": firestore_database_id(),
        "credentialProjectId": parsed_credentials.get("project_id"),
        "credentialFingerprint": hashlib.sha256(raw_credentials.encode()).hexdigest()[:16] if raw_credentials else None,
        "credentialEmailFingerprint": hashlib.sha256(client_email.encode()).hexdigest()[:12] if client_email else None,
    }


def firebase_check_revoked() -> bool:
    return os.getenv("FIREBASE_CHECK_REVOKED", "false").strip().lower() in {"1", "true", "yes"}


async def principal(request: Request) -> Principal:
    authorization = request.headers.get("x-locus-id-token") or request.headers.get("x-firebase-authorization") or request.headers.get("authorization", "")
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="A Firebase ID token is required.")
    try:
        firebase_client()
        decoded = auth.verify_id_token(authorization.removeprefix("Bearer "), check_revoked=firebase_check_revoked())
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="The Firebase ID token was not accepted.") from exc
    return Principal(uid=decoded["uid"], email=decoded.get("email"), display_name=decoded.get("name"))


def workspaces_ref():
    return firebase_client().collection(ROOT).document(NAMESPACE).collection("workspaces")


def workspace_ref(workspace_id: str):
    return workspaces_ref().document(workspace_id)


def member_ref(workspace_id: str, uid: str):
    return workspace_ref(workspace_id).collection("members").document(uid)


def reviewer_invitations_ref(workspace_id: str):
    return workspace_ref(workspace_id).collection("reviewerInvitations")


def organization_contact_requests_ref():
    return firebase_client().collection(ROOT).document(NAMESPACE).collection("organizationContactRequests")


def organization_contact_events_ref():
    return firebase_client().collection(ROOT).document(NAMESPACE).collection("organizationContactRequestEvents")


def require_role(workspace_id: str, user: Principal, roles: set[str]) -> dict:
    member = member_ref(workspace_id, user.uid).get()
    if not member.exists or (member.to_dict() or {}).get("role") not in roles:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Your workspace role does not permit this action.")
    return member.to_dict() or {}


def now() -> datetime:
    return datetime.now(timezone.utc)


def normalized_email(value: str) -> str:
    email = value.strip().casefold()
    if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="A valid email address is required.")
    return email


def invitation_code_hash(code: str) -> str:
    return hashlib.sha256(code.encode("utf-8")).hexdigest()


def contact_request_reviewer_uids() -> set[str]:
    return {uid.strip() for uid in os.getenv("CONTACT_REQUEST_REVIEWER_UIDS", "").split(",") if uid.strip()}


def require_contact_request_reviewer(user: Principal) -> None:
    allowed = contact_request_reviewer_uids()
    if not allowed or user.uid not in allowed:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Your account is not permitted to review organization contact requests.")


def enforce_contact_rate_limit(request: Request) -> None:
    forwarded = request.headers.get("x-forwarded-for", "").split(",")[0].strip()
    client_key = forwarded or (request.client.host if request.client else "unknown")
    key = hashlib.sha256(client_key.encode("utf-8")).hexdigest()
    current = time.time()
    retained = [created for created in _contact_request_windows.get(key, []) if current - created < CONTACT_RATE_LIMIT_WINDOW_SECONDS]
    if len(retained) >= CONTACT_RATE_LIMIT_MAX_REQUESTS:
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="Please wait before submitting another organization request.")
    retained.append(current)
    _contact_request_windows[key] = retained


def write_contact_request_audit(request_id: str, user: Principal, action: str) -> None:
    organization_contact_events_ref().document().set({"action": action, "actorUid": user.uid, "requestId": request_id, "createdAt": now(), "immutable": True})


def redact_metadata(metadata: dict | None) -> dict:
    if not metadata:
        return {}
    allowed = {"variantCount", "hpoTermCount", "exportFormat", "deletedResourceType", "deletedResourceId", "idempotentReuse"}
    return {key: value for key, value in metadata.items() if key in allowed and isinstance(value, (str, int, float, bool))}


def write_audit(workspace_id: str, user: Principal, action: str, resource_type: str, resource_id: str, metadata: dict | None = None) -> None:
    workspace_ref(workspace_id).collection("auditEvents").document().set({"action": action, "actorUid": user.uid, "workspaceId": workspace_id, "resourceType": resource_type, "resourceId": resource_id, "createdAt": now(), "metadata": redact_metadata(metadata)})


def persist_model_release(metadata: dict) -> None:
    release_id = hashlib.sha256(metadata["modelRelease"].encode()).hexdigest()[:32]
    firebase_client().collection(ROOT).document(NAMESPACE).collection("modelReleases").document(release_id).set({
        "releaseId": release_id,
        "modelRelease": metadata["modelRelease"],
        "datasetRelease": metadata["datasetRelease"],
        "normalizationVersion": metadata["normalizationVersion"],
        "releaseMode": metadata["releaseMode"],
        "lifecycleState": metadata["lifecycleState"],
        "approval": metadata["approval"],
        "modalities": metadata["modalities"],
        "calibration": metadata["calibration"],
        "createdAt": now(),
        "immutable": True,
    }, merge=True)


@lru_cache
def release_metadata() -> dict:
    repository = os.getenv("HF_MODEL_REPO_ID")
    revision = os.getenv("HF_MODEL_REVISION")
    release_path = os.getenv("HF_MODEL_RELEASE_PATH")
    dataset_release = os.getenv("DATASET_RELEASE_ID")
    if not repository or not revision or not release_path or not dataset_release:
        raise RuntimeError("A pinned model repository, revision, release path, and dataset release are required before inference can start.")
    lifecycle_state = os.getenv("MODEL_RELEASE_LIFECYCLE_STATE", "research_ready").strip()
    if lifecycle_state not in RELEASE_STATES:
        raise RuntimeError("MODEL_RELEASE_LIFECYCLE_STATE is invalid for the configured release.")
    return {
        "repository": repository,
        "revision": revision,
        "releasePath": release_path.strip("/"),
        # Client-visible provenance label: a version tag only, never the
        # internal Hugging Face repository/revision (see repository/revision
        # above, used directly for the actual checkpoint download).
        "modelRelease": release_path.strip("/").rsplit("/", 1)[-1],
        "datasetRelease": dataset_release,
        "normalizationVersion": os.getenv("NORMALIZATION_VERSION", "1.0"),
        "releaseMode": "research_only_sequence_baseline",
        "lifecycleState": lifecycle_state,
        "approval": {
            "state": os.getenv("MODEL_RELEASE_APPROVAL_STATE", "baseline_reviewed"),
            "reference": os.getenv("MODEL_RELEASE_APPROVAL_REFERENCE", "sequence-only-baseline"),
        },
        "calibration": {
            "method": "temperature_scaling",
            "artifact": os.getenv("MODEL_CALIBRATION_ARTIFACT", f"{release_path.strip('/')}/calibration.json"),
            "validationSplit": os.getenv("MODEL_CALIBRATION_VALIDATION_SPLIT", "gene_held_out"),
            "temperatureSource": "calibration.json",
        },
        "modalities": {
            "sequence": {"state": "available", "artifact": dataset_release, "sourceArtifact": f"{release_path.strip('/')}/feature_config.json", "coverage": "released amino-acid substitution and capped position baseline"},
            "conservation": {"state": "unreleased", "artifact": None, "sourceArtifact": None, "coverage": "not included in this pinned baseline"},
            "phenotype": {"state": "unreleased", "artifact": None, "sourceArtifact": None, "coverage": "not included in this pinned baseline"},
            "structure": {"state": "unreleased", "artifact": None, "sourceArtifact": None, "coverage": "not included in this pinned baseline"},
        },
    }


def require_research_ready_release(metadata: dict) -> None:
    if metadata.get("lifecycleState") != "research_ready":
        raise RuntimeError("Only research-ready model releases may be activated for protected analysis inference.")


def require_torch() -> None:
    if torch is None:
        raise RuntimeError("Torch is unavailable; protected model inference remains unavailable rather than falling back to an unvalidated scorer.")


class SequenceOnlyBaseline(nn.Module):
    def __init__(self) -> None:
        super().__init__()
        self.layers = nn.Sequential(nn.Linear(41, 128), nn.GELU(), nn.Dropout(0.15), nn.Linear(128, 1))

    def forward(self, values: torch.Tensor) -> torch.Tensor:
        return self.layers(values).squeeze(-1)


@lru_cache
def load_sequence_baseline() -> tuple[SequenceOnlyBaseline, float]:
    require_torch()
    metadata = release_metadata()
    require_research_ready_release(metadata)
    checkpoint_path = hf_hub_download(repo_id=metadata["repository"], filename=f"{metadata['releasePath']}/checkpoint.pt", revision=metadata["revision"], token=os.getenv("HF_TOKEN"))
    calibration_path = hf_hub_download(repo_id=metadata["repository"], filename=f"{metadata['releasePath']}/calibration.json", revision=metadata["revision"], token=os.getenv("HF_TOKEN"))
    state = torch.load(checkpoint_path, map_location="cpu", weights_only=True)
    if state.get("architecture") != "sequence_only_mlp_v1":
        raise RuntimeError("The pinned checkpoint architecture is not supported by this release loader.")
    model = SequenceOnlyBaseline()
    model.load_state_dict(state["state_dict"], strict=True)
    model.eval()
    with open(calibration_path, encoding="utf-8") as calibration_file:
        temperature = float(json.load(calibration_file)["temperature"])
    if not 0.25 <= temperature <= 4.0:
        raise RuntimeError("The pinned calibration temperature is outside accepted bounds.")
    return model, temperature


def encode_variant(variant: Variant) -> tuple[torch.Tensor, bool]:
    require_torch()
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


def score_variant(variant: Variant, model: SequenceOnlyBaseline, temperature: float, metadata: dict) -> dict:
    features, position_out_of_domain = encode_variant(variant)
    with torch.inference_mode():
        logit = float(model(features).item())
    probability = float(torch.sigmoid(torch.tensor(logit / temperature)).item())
    conservation = conservation_abstention(genome_build=variant.genome_build, chromosome=variant.chromosome, position=variant.position, artifact=None)
    return {
        "variantKey": f"{variant.gene}:{variant.transcript}:p.{variant.reference_amino_acid.upper()}{variant.protein_position}{variant.alternate_amino_acid.upper()}",
        "gene": variant.gene,
        "pathogenicityProbability": probability,
        "uncertainty": {"epistemic": None, "aleatoric": None, "ood": position_out_of_domain, "calibratedInterval": None, "limitation": "This pinned research baseline applies temperature scaling but does not estimate per-variant uncertainty intervals."},
        "ddg": {"estimate": None, "interval": None},
        "modeOfAction": [],
        "modalities": {"structure": "missing", "conservation": "missing", "phenotype": "missing", "inferencePath": "sequence_only"},
        "conservationAbstention": conservation,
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


def dispatch_signed_inference(workspace_id: str, analysis_id: str, payload: AnalysisPayload) -> dict:
    secret = os.getenv("ORCHESTRATOR_TO_INFERENCE_SECRET")
    if not secret:
        raise RuntimeError("The internal inference signing secret is not configured.")
    request_body = json.dumps({"workspaceId": workspace_id, "analysisId": analysis_id, "payload": payload.model_dump(by_alias=True)}, separators=(",", ":"))
    timestamp = str(int(time.time()))
    signature = hmac.new(secret.encode(), f"{timestamp}.{request_body}".encode(), hashlib.sha256).hexdigest()
    internal_url = os.getenv("INTERNAL_INFERENCE_URL", "http://127.0.0.1:7860/internal/v1/infer")
    response = httpx.post(internal_url, content=request_body, headers={"Content-Type": "application/json", "X-Request-Timestamp": timestamp, "X-Request-Signature": signature}, timeout=120)
    response.raise_for_status()
    return response.json()


def process_analysis(workspace_id: str, analysis_id: str, payload: AnalysisPayload) -> None:
    reference = workspace_ref(workspace_id).collection("analyses").document(analysis_id)
    try:
        reference.update({"status": "running", "updatedAt": now()})
        result = dispatch_signed_inference(workspace_id, analysis_id, payload)
        reference.update({"status": "succeeded", "result": result, "modelRelease": result.get("modelRelease"), "datasetRelease": result.get("datasetRelease"), "updatedAt": now()})
        persist_model_release(release_metadata())
    except Exception as exc:
        reference.update({"status": "failed", "errorCode": "INFERENCE_UNAVAILABLE", "failureReason": str(exc)[:240], "updatedAt": now()})


@app.get("/health")
def health() -> dict:
    try:
        metadata = release_metadata()
        load_sequence_baseline()
        return {"status": "ready", "service": "locus-secure-backend", "releaseMode": "research_only_sequence_baseline", "firebaseRuntime": firebase_runtime_fingerprint(), **metadata}
    except Exception as exc:
        return {"status": "not_ready", "service": "locus-secure-backend", "reason": str(exc)}


@app.post("/v1/workspaces", status_code=status.HTTP_201_CREATED)
def create_workspace(request: CreateWorkspace, user: Principal = Depends(principal)) -> dict:
    reference = workspaces_ref().document()
    timestamp = now()
    reference.set({"name": request.name, "ownerUid": user.uid, "createdAt": timestamp, "updatedAt": timestamp})
    member_ref(reference.id, user.uid).set({"uid": user.uid, "role": "owner", "email": user.email, "createdAt": timestamp})
    write_audit(reference.id, user, "workspace.created", "workspace", reference.id)
    return {"id": reference.id, "name": request.name, "role": "owner", "createdAt": timestamp.isoformat()}


@app.get("/v1/workspaces")
def list_workspaces(user: Principal = Depends(principal)) -> dict:
    output = []
    for snapshot in workspaces_ref().stream():
        membership = member_ref(snapshot.id, user.uid).get()
        if membership.exists:
            output.append({"id": snapshot.id, **(snapshot.to_dict() or {}), "role": (membership.to_dict() or {}).get("role")})
    return {"workspaces": output}


@app.get("/v1/workspaces/{workspace_id}/reviewer-invitations")
def list_reviewer_invitations(workspace_id: str, user: Principal = Depends(principal)) -> dict:
    require_role(workspace_id, user, {"owner", "admin"})
    invitations = []
    for snapshot in reviewer_invitations_ref(workspace_id).order_by("createdAt", direction=firestore.Query.DESCENDING).limit(100).stream():
        document = snapshot.to_dict() or {}
        invitations.append({"id": snapshot.id, "email": document.get("email"), "role": "reviewer", "status": document.get("status"), "createdAt": document.get("createdAt"), "expiresAt": document.get("expiresAt"), "acceptedAt": document.get("acceptedAt"), "revokedAt": document.get("revokedAt")})
    return {"invitations": invitations}


@app.post("/v1/workspaces/{workspace_id}/reviewer-invitations", status_code=status.HTTP_201_CREATED)
def create_reviewer_invitation(workspace_id: str, request: CreateReviewerInvitation, user: Principal = Depends(principal)) -> dict:
    require_role(workspace_id, user, {"owner", "admin"})
    email = normalized_email(request.email)
    timestamp = now()
    invitation_code = secrets.token_urlsafe(24)
    reference = reviewer_invitations_ref(workspace_id).document()
    expires_at = timestamp + timedelta(days=request.expires_in_days)
    reference.set({"email": email, "role": "reviewer", "status": "pending", "codeHash": invitation_code_hash(invitation_code), "createdByUid": user.uid, "createdAt": timestamp, "expiresAt": expires_at, "clinicalReleaseAuthority": False})
    write_audit(workspace_id, user, "reviewer_invitation.created", "reviewer_invitation", reference.id)
    return {"invitationId": reference.id, "email": email, "role": "reviewer", "status": "pending", "expiresAt": expires_at.isoformat(), "acceptanceCode": invitation_code, "safety": "The acceptance code is shown once. Reviewer membership never grants model-release approval or clinical authority."}


@app.post("/v1/workspaces/{workspace_id}/reviewer-invitations/{invitation_id}/redeem")
def redeem_reviewer_invitation(workspace_id: str, invitation_id: str, request: RedeemReviewerInvitation, user: Principal = Depends(principal)) -> dict:
    reference = reviewer_invitations_ref(workspace_id).document(invitation_id)
    snapshot = reference.get()
    if not snapshot.exists:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="The reviewer invitation was not found.")
    invitation = snapshot.to_dict() or {}
    if invitation.get("status") != "pending" or not isinstance(invitation.get("expiresAt"), datetime) or invitation["expiresAt"] <= now():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="The reviewer invitation is not available for acceptance.")
    if normalized_email(user.email or "") != invitation.get("email") or not hmac.compare_digest(invitation_code_hash(request.code), str(invitation.get("codeHash", ""))):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="This reviewer invitation cannot be accepted by the current account.")
    existing_member = member_ref(workspace_id, user.uid).get()
    if existing_member.exists:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="This account already has workspace access and cannot redeem a reviewer invitation.")
    timestamp = now()
    member_ref(workspace_id, user.uid).set({"uid": user.uid, "role": "reviewer", "email": invitation["email"], "createdAt": timestamp, "invitationId": invitation_id, "clinicalReleaseAuthority": False})
    reference.update({"status": "accepted", "acceptedAt": timestamp, "acceptedByUid": user.uid, "codeHash": None})
    write_audit(workspace_id, user, "reviewer_invitation.accepted", "reviewer_invitation", invitation_id)
    return {"workspaceId": workspace_id, "role": "reviewer", "accepted": True, "safety": "Reviewer access is read-only for protected results and does not grant clinical-release approval."}


@app.post("/v1/workspaces/{workspace_id}/reviewer-invitations/{invitation_id}/revoke")
def revoke_reviewer_invitation(workspace_id: str, invitation_id: str, user: Principal = Depends(principal)) -> dict:
    require_role(workspace_id, user, {"owner", "admin"})
    reference = reviewer_invitations_ref(workspace_id).document(invitation_id)
    snapshot = reference.get()
    if not snapshot.exists:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="The reviewer invitation was not found.")
    invitation = snapshot.to_dict() or {}
    if invitation.get("status") != "pending":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Only pending reviewer invitations can be revoked.")
    reference.update({"status": "revoked", "revokedAt": now(), "revokedByUid": user.uid, "codeHash": None})
    write_audit(workspace_id, user, "reviewer_invitation.revoked", "reviewer_invitation", invitation_id)
    return {"invitationId": invitation_id, "revoked": True}


@app.post("/v1/contact-requests", status_code=status.HTTP_201_CREATED)
def create_organization_contact_request(payload: OrganizationContactRequest, request: Request, user: Principal = Depends(principal)) -> dict:
    enforce_contact_rate_limit(request)
    reference = organization_contact_requests_ref().document()
    timestamp = now()
    reference.set({"organization": payload.organization.strip(), "name": payload.name.strip(), "email": normalized_email(payload.email), "message": payload.message.strip(), "consent": True, "status": "received", "createdByUid": user.uid, "createdAt": timestamp, "updatedAt": timestamp})
    write_contact_request_audit(reference.id, user, "contact_request.created")
    return {"requestId": reference.id, "received": True, "message": "Your organization request was received. Do not include patient information in this form."}


@app.get("/v1/contact-requests")
def list_organization_contact_requests(user: Principal = Depends(principal)) -> dict:
    require_contact_request_reviewer(user)
    requests = [{"id": snapshot.id, **(snapshot.to_dict() or {})} for snapshot in organization_contact_requests_ref().order_by("createdAt", direction=firestore.Query.DESCENDING).limit(100).stream()]
    return {"requests": requests}


@app.post("/v1/contact-requests/{request_id}/status")
def update_organization_contact_request(request_id: str, payload: ContactRequestStatusUpdate, user: Principal = Depends(principal)) -> dict:
    require_contact_request_reviewer(user)
    reference = organization_contact_requests_ref().document(request_id)
    if not reference.get().exists:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="The organization request was not found.")
    reference.update({"status": payload.status, "updatedAt": now(), "reviewedByUid": user.uid})
    write_contact_request_audit(request_id, user, f"contact_request.{payload.status}")
    return {"requestId": request_id, "status": payload.status}


@app.post("/v1/workspaces/{workspace_id}/cases", status_code=status.HTTP_201_CREATED)
def create_case(workspace_id: str, request: CreateCase, user: Principal = Depends(principal)) -> dict:
    require_role(workspace_id, user, {"owner", "admin", "analyst"})
    reference = workspace_ref(workspace_id).collection("cases").document()
    timestamp = now()
    reference.set({"name": request.name, "description": request.description, "retentionDays": request.retention_days, "createdByUid": user.uid, "createdAt": timestamp, "updatedAt": timestamp, "status": "draft"})
    write_audit(workspace_id, user, "case.created", "case", reference.id)
    return {"id": reference.id, "name": request.name, "description": request.description, "status": "draft", "retentionDays": request.retention_days, "createdAt": timestamp.isoformat(), "updatedAt": timestamp.isoformat()}


@app.get("/v1/workspaces/{workspace_id}/cases")
def list_cases(workspace_id: str, user: Principal = Depends(principal)) -> dict:
    require_role(workspace_id, user, {"owner", "admin", "analyst", "reviewer"})
    cases = [{"id": snapshot.id, **(snapshot.to_dict() or {})} for snapshot in workspace_ref(workspace_id).collection("cases").order_by("updatedAt", direction=firestore.Query.DESCENDING).stream()]
    return {"cases": cases}


@app.post("/v1/analyses", status_code=status.HTTP_202_ACCEPTED)
def create_analysis(payload: AnalysisPayload, background_tasks: BackgroundTasks, user: Principal = Depends(principal)) -> dict:
    require_role(payload.workspace_id, user, {"owner", "admin", "analyst"})
    case_reference = workspace_ref(payload.workspace_id).collection("cases").document(payload.case_id)
    if not case_reference.get().exists:
        raise HTTPException(status_code=404, detail="The requested case does not exist in this workspace.")
    idempotency_reference = workspace_ref(payload.workspace_id).collection("idempotency").document(hashlib.sha256(payload.idempotency_key.encode()).hexdigest())
    existing = idempotency_reference.get()
    if existing.exists:
        analysis_id = (existing.to_dict() or {}).get("analysisId")
        return {"analysisId": analysis_id, "status": "queued", "expertReviewRequired": True, "safety": {"expertReviewRequired": True, "message": "Research decision support only. A qualified genetics professional must review every result with laboratory and clinical evidence."}}
    analysis_reference = workspace_ref(payload.workspace_id).collection("analyses").document()
    timestamp = now()
    analysis_reference.set({"status": "queued", "caseId": payload.case_id, "createdByUid": user.uid, "createdAt": timestamp, "updatedAt": timestamp, "request": payload.model_dump(by_alias=True), "contractVersion": payload.contract_version, "expertReviewRequired": True})
    idempotency_reference.set({"analysisId": analysis_reference.id, "createdAt": timestamp})
    write_audit(payload.workspace_id, user, "analysis.submitted", "analysis", analysis_reference.id, {"variantCount": len(payload.variants), "hpoTermCount": len(payload.hpo_terms)})
    background_tasks.add_task(process_analysis, payload.workspace_id, analysis_reference.id, payload)
    return {"analysisId": analysis_reference.id, "status": "queued", "expertReviewRequired": True, "safety": {"expertReviewRequired": True, "message": "Research decision support only. A qualified genetics professional must review every result with laboratory and clinical evidence."}}


@app.get("/v1/workspaces/{workspace_id}/analyses/{analysis_id}/export")
def export_analysis(workspace_id: str, analysis_id: str, user: Principal = Depends(principal)) -> dict:
    require_role(workspace_id, user, {"owner", "admin", "analyst", "reviewer"})
    snapshot = workspace_ref(workspace_id).collection("analyses").document(analysis_id).get()
    if not snapshot.exists:
        raise HTTPException(status_code=404, detail="The requested analysis does not exist in this workspace.")
    document = snapshot.to_dict() or {}
    export_reference = workspace_ref(workspace_id).collection("exports").document()
    export_reference.set({"exportId": export_reference.id, "analysisId": analysis_id, "workspaceId": workspace_id, "format": "json", "createdByUid": user.uid, "createdAt": now(), "modelRelease": document.get("modelRelease"), "datasetRelease": document.get("datasetRelease")})
    write_audit(workspace_id, user, "analysis.exported", "export", export_reference.id, {"exportFormat": "json"})
    return {"exportVersion": "1.0", "exportId": export_reference.id, "analysisId": analysis_id, "workspaceId": workspace_id, "exportedAt": now().isoformat(), "analysis": document}


@app.delete("/v1/workspaces/{workspace_id}/cases/{case_id}")
def delete_case(workspace_id: str, case_id: str, user: Principal = Depends(principal)) -> dict:
    require_role(workspace_id, user, {"owner", "admin"})
    case_reference = workspace_ref(workspace_id).collection("cases").document(case_id)
    if not case_reference.get().exists:
        raise HTTPException(status_code=404, detail="The requested case does not exist in this workspace.")
    analyses = list(workspace_ref(workspace_id).collection("analyses").where("caseId", "==", case_id).stream())
    deletion_reference = workspace_ref(workspace_id).collection("deletions").document()
    deletion_reference.set({"deletionId": deletion_reference.id, "resourceType": "case", "resourceId": case_id, "workspaceId": workspace_id, "requestedByUid": user.uid, "reason": "manual_case_deletion", "createdAt": now(), "deletedAnalysisCount": len(analyses), "status": "requested"})
    for analysis in analyses:
        analysis.reference.delete()
    case_reference.delete()
    deletion_reference.update({"status": "completed", "completedAt": now()})
    write_audit(workspace_id, user, "case.deleted", "deletion", deletion_reference.id, {"deletedResourceType": "case", "deletedResourceId": case_id})
    return {"deleted": True, "caseId": case_id, "deletedAnalysisCount": len(analyses)}


@app.get("/v1/workspaces/{workspace_id}/audit-events")
def list_audit_events(workspace_id: str, user: Principal = Depends(principal)) -> dict:
    require_role(workspace_id, user, {"owner", "admin", "reviewer"})
    events = [{"id": event.id, **(event.to_dict() or {})} for event in workspace_ref(workspace_id).collection("auditEvents").order_by("createdAt", direction=firestore.Query.DESCENDING).limit(100).stream()]
    return {"events": events}


def retention_expired_case_ids(cases: list[dict], timestamp: datetime) -> list[str]:
    expired = []
    for case in cases:
        created_at = case.get("createdAt")
        retention_days = int(case.get("retentionDays", 365))
        age_days = (timestamp - created_at).total_seconds() / 86400 if isinstance(created_at, datetime) else 0
        if age_days >= retention_days:
            expired.append(str(case["id"]))
    return expired


@app.post("/v1/workspaces/{workspace_id}/retention/execute")
def execute_retention(workspace_id: str, user: Principal = Depends(principal)) -> dict:
    require_role(workspace_id, user, {"owner", "admin"})
    timestamp = now()
    cases = [{"id": case.id, **(case.to_dict() or {})} for case in workspace_ref(workspace_id).collection("cases").stream()]
    expired = retention_expired_case_ids(cases, timestamp)
    for case_id in expired:
        delete_case(workspace_id, case_id, user)
    write_audit(workspace_id, user, "retention.executed", "retention", workspace_id, {"deletedResourceType": "expired_cases", "deletedResourceId": workspace_id})
    return {"workspaceId": workspace_id, "evaluatedAt": timestamp.isoformat(), "deletedCaseIds": expired, "deletedCount": len(expired), "policy": "case.createdAt + retentionDays"}


@app.get("/v1/releases")
def get_release(user: Principal = Depends(principal)) -> dict:
    del user
    return release_metadata() | {"releaseMode": "research_only_sequence_baseline", "expertReviewRequired": True}


@app.get("/v1/workspaces/{workspace_id}/analyses/{analysis_id}")
def get_analysis(workspace_id: str, analysis_id: str, user: Principal = Depends(principal)) -> dict:
    require_role(workspace_id, user, {"owner", "admin", "analyst", "reviewer"})
    snapshot = workspace_ref(workspace_id).collection("analyses").document(analysis_id).get()
    if not snapshot.exists:
        raise HTTPException(status_code=404, detail="The requested analysis does not exist in this workspace.")
    document = snapshot.to_dict() or {}
    return {"analysisId": analysis_id, "status": document.get("status"), "expertReviewRequired": True, "modelRelease": document.get("modelRelease"), "datasetRelease": document.get("datasetRelease"), "result": document.get("result"), "errorCode": document.get("errorCode"), "safety": {"expertReviewRequired": True, "message": "Research decision support only. A qualified genetics professional must review every result with laboratory and clinical evidence."}}


@app.post("/internal/v1/infer")
async def internal_infer(request: Request, x_request_timestamp: str | None = Header(default=None), x_request_signature: str | None = Header(default=None)) -> dict:
    raw_body = await request.body()
    secret = os.getenv("ORCHESTRATOR_TO_INFERENCE_SECRET")
    if not secret or not x_request_timestamp or not x_request_signature:
        raise HTTPException(status_code=401, detail="A signed internal request is required.")
    try:
        request_time = int(x_request_timestamp)
    except ValueError as exc:
        raise HTTPException(status_code=401, detail="The internal request timestamp is invalid.") from exc
    if abs(time.time() - request_time) > 300:
        raise HTTPException(status_code=401, detail="The internal request has expired.")
    expected = hmac.new(secret.encode(), f"{x_request_timestamp}.{raw_body.decode()}".encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, x_request_signature):
        raise HTTPException(status_code=401, detail="The internal request signature was not accepted.")
    try:
        internal = InternalRequest.model_validate_json(raw_body)
        metadata = release_metadata()
        model, temperature = load_sequence_baseline()
        ranked = sorted((score_variant(variant, model, temperature, metadata) for variant in internal.payload.variants), key=lambda item: item["pathogenicityProbability"], reverse=True)
        return {"contractVersion": "1.0", "analysisId": internal.analysisId, "modelRelease": metadata["modelRelease"], "datasetRelease": metadata["datasetRelease"], "expertReviewRequired": True, "rankedVariants": ranked}
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Inference is unavailable until a validated model release is pinned.") from exc


@app.post("/internal/v1/shadow/conservation")
async def shadow_conservation(request: Request, x_request_timestamp: str | None = Header(default=None), x_request_signature: str | None = Header(default=None)) -> dict:
    """Return a locally indexed phyloP observation for an isolated shadow candidate only.

    This endpoint accepts the same signed service-to-service contract as inference,
    but it is unavailable unless the process is explicitly configured as a shadow
    candidate. It never invokes the active baseline scorer or returns a probability.
    """
    raw_body = await request.body()
    secret = os.getenv("ORCHESTRATOR_TO_INFERENCE_SECRET")
    if not secret or not x_request_timestamp or not x_request_signature:
        raise HTTPException(status_code=401, detail="A signed internal request is required.")
    try:
        request_time = int(x_request_timestamp)
    except ValueError as exc:
        raise HTTPException(status_code=401, detail="The internal request timestamp is invalid.") from exc
    if abs(time.time() - request_time) > 300:
        raise HTTPException(status_code=401, detail="The internal request has expired.")
    expected = hmac.new(secret.encode(), f"{x_request_timestamp}.{raw_body.decode()}".encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, x_request_signature):
        raise HTTPException(status_code=401, detail="The internal request signature was not accepted.")
    if not shadow_lookup_enabled():
        raise HTTPException(status_code=404, detail="Conservation shadow lookup is not enabled for this release.")
    try:
        payload = ShadowConservationRequest.model_validate_json(raw_body)
        observation = shadow_conservation_observation(
            genome_build=payload.variant.genome_build,
            chromosome=payload.variant.chromosome,
            position=payload.variant.position,
        )
        return {"shadowOnly": True, "expertReviewRequired": True, "observation": observation}
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Shadow conservation observation is unavailable until its local artifact is validated.") from exc
