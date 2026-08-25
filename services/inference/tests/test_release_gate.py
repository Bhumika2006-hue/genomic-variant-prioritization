import os
import asyncio
from pathlib import Path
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


def test_hugging_face_image_includes_conservation_contract_module():
    dockerfile = Path(__file__).resolve().parents[1] / "Dockerfile"
    assert "COPY conservation.py ." in dockerfile.read_text(encoding="utf-8")


def test_internal_inference_requires_a_signed_request(monkeypatch):
    monkeypatch.setenv("ORCHESTRATOR_TO_INFERENCE_SECRET", "x" * 32)
    import app
    response = TestClient(app.app).post("/internal/v1/infer", json={})
    assert response.status_code == 401


def test_active_baseline_does_not_expose_shadow_conservation_without_explicit_shadow_configuration(monkeypatch):
    import hashlib
    import hmac
    import json
    import time
    import app

    monkeypatch.setenv("ORCHESTRATOR_TO_INFERENCE_SECRET", "x" * 32)
    monkeypatch.delenv("CONSERVATION_SHADOW_ENABLED", raising=False)
    request_body = json.dumps(
        {
            "variant": {
                "gene": "GENE",
                "transcript": "NM_000001.1",
                "proteinPosition": 42,
                "referenceAminoAcid": "R",
                "alternateAminoAcid": "W",
                "genomeBuild": "GRCh38",
                "chromosome": "17",
                "position": 43044295,
            }
        },
        separators=(",", ":"),
    )
    timestamp = str(int(time.time()))
    signature = hmac.new(("x" * 32).encode(), f"{timestamp}.{request_body}".encode(), hashlib.sha256).hexdigest()
    response = TestClient(app.app).post(
        "/internal/v1/shadow/conservation",
        content=request_body,
        headers={"Content-Type": "application/json", "X-Request-Timestamp": timestamp, "X-Request-Signature": signature},
    )
    assert response.status_code == 404


def test_principal_accepts_proxy_safe_firebase_header(monkeypatch):
    from starlette.requests import Request
    import app

    initialized = []
    monkeypatch.setattr(app, "firebase_client", lambda: initialized.append(True))
    verification_options = []
    monkeypatch.setattr(app.auth, "verify_id_token", lambda token, check_revoked: verification_options.append(check_revoked) or {"uid": "proxy-safe-user", "email": "smoke@example.invalid"})
    request = Request({"type": "http", "method": "GET", "path": "/", "headers": [(b"x-locus-id-token", b"Bearer signed-token")]})
    user = asyncio.run(app.principal(request))
    assert user.uid == "proxy-safe-user"
    assert initialized == [True]
    assert verification_options == [False]


def test_firebase_revocation_check_can_be_enabled(monkeypatch):
    import app

    monkeypatch.setenv("FIREBASE_CHECK_REVOKED", "true")
    assert app.firebase_check_revoked() is True


def test_firestore_enterprise_database_id_defaults_to_existing_default(monkeypatch):
    import app

    monkeypatch.delenv("FIRESTORE_DATABASE_ID", raising=False)
    assert app.firestore_database_id() == "default"
    monkeypatch.setenv("FIRESTORE_DATABASE_ID", "other-tenant-db")
    assert app.firestore_database_id() == "other-tenant-db"


def test_firebase_runtime_fingerprint_never_returns_raw_credentials(monkeypatch):
    import app

    credentials_json = '{"project_id":"cabbage-guard","client_email":"admin@example.invalid","private_key":"not-for-output"}'
    monkeypatch.setenv("FIREBASE_PROJECT_ID", "cabbage-guard")
    monkeypatch.setenv("FIREBASE_ADMIN_CREDENTIALS_JSON", credentials_json)
    fingerprint = app.firebase_runtime_fingerprint()
    assert fingerprint["configuredProjectId"] == "cabbage-guard"
    assert fingerprint["credentialProjectId"] == "cabbage-guard"
    assert "not-for-output" not in str(fingerprint)
    assert len(fingerprint["credentialFingerprint"]) == 16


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


def test_shadow_lookup_configuration_cannot_change_active_sequence_baseline_output(monkeypatch):
    import app

    monkeypatch.setenv("HF_MODEL_REPO_ID", "owner/research-model")
    monkeypatch.setenv("HF_MODEL_REVISION", "immutable-revision")
    monkeypatch.setenv("HF_MODEL_RELEASE_PATH", "releases/test")
    monkeypatch.setenv("DATASET_RELEASE_ID", "test-dataset")
    monkeypatch.setenv("CONSERVATION_SHADOW_ENABLED", "true")
    monkeypatch.setenv("CONSERVATION_SHADOW_RELEASE_MODE", "shadow")
    app.release_metadata.cache_clear()
    model = app.SequenceOnlyBaseline()
    output = app.score_variant(
        app.Variant(
            gene="GENE",
            transcript="NM_000001.1",
            protein_position=42,
            reference_amino_acid="R",
            alternate_amino_acid="W",
            genome_build="GRCh38",
            chromosome="17",
            position=43044295,
        ),
        model,
        1.0,
        app.release_metadata(),
    )
    assert output["modalities"]["inferencePath"] == "sequence_only"
    assert output["modalities"]["conservation"] == "missing"
    assert output["conservationAbstention"]["state"] == "unreleased"


def test_release_metadata_persists_baseline_modality_governance(monkeypatch):
    import app

    monkeypatch.setenv("HF_MODEL_REPO_ID", "owner/research-model")
    monkeypatch.setenv("HF_MODEL_REVISION", "immutable-revision")
    monkeypatch.setenv("HF_MODEL_RELEASE_PATH", "releases/test")
    monkeypatch.setenv("DATASET_RELEASE_ID", "test-dataset")
    monkeypatch.setenv("MODEL_RELEASE_LIFECYCLE_STATE", "research_ready")
    app.release_metadata.cache_clear()
    metadata = app.release_metadata()
    assert metadata["lifecycleState"] == "research_ready"
    assert metadata["modalities"]["sequence"]["state"] == "available"
    assert metadata["modalities"]["conservation"]["state"] == "unreleased"


def test_non_research_ready_release_cannot_be_activated(monkeypatch):
    import app

    monkeypatch.setenv("HF_MODEL_REPO_ID", "owner/research-model")
    monkeypatch.setenv("HF_MODEL_REVISION", "immutable-revision")
    monkeypatch.setenv("HF_MODEL_RELEASE_PATH", "releases/test")
    monkeypatch.setenv("DATASET_RELEASE_ID", "test-dataset")
    monkeypatch.setenv("MODEL_RELEASE_LIFECYCLE_STATE", "shadow")
    app.release_metadata.cache_clear()
    try:
        app.require_research_ready_release(app.release_metadata())
    except RuntimeError as error:
        assert "research-ready" in str(error)
    else:
        raise AssertionError("A shadow release was incorrectly accepted for protected activation.")


def test_persisted_model_release_contains_calibration_and_source_artifacts(monkeypatch):
    import app

    captured = {}

    class ReleaseDocument:
        def set(self, data, **kwargs):
            captured.update({"data": data, "kwargs": kwargs})

    class Releases:
        def document(self, identifier):
            return ReleaseDocument()

    class NamespaceDocument:
        def collection(self, name):
            assert name == "modelReleases"
            return Releases()

    class RootCollection:
        def document(self, identifier):
            assert identifier == app.NAMESPACE
            return NamespaceDocument()

    class Client:
        def collection(self, name):
            assert name == app.ROOT
            return RootCollection()

    monkeypatch.setattr(app, "firebase_client", lambda: Client())
    metadata = {
        "modelRelease": "owner/model@revision:releases/test",
        "datasetRelease": "dataset@revision",
        "normalizationVersion": "1.0",
        "releaseMode": "research_only_sequence_baseline",
        "lifecycleState": "research_ready",
        "approval": {"state": "baseline_reviewed", "reference": "review-1"},
        "calibration": {"method": "temperature_scaling", "artifact": "releases/test/calibration.json", "validationSplit": "gene_held_out", "temperatureSource": "calibration.json"},
        "modalities": {"sequence": {"state": "available", "artifact": "dataset@revision", "sourceArtifact": "releases/test/feature_config.json", "coverage": "baseline"}},
    }
    app.persist_model_release(metadata)
    assert captured["data"]["lifecycleState"] == "research_ready"
    assert captured["data"]["approval"]["reference"] == "review-1"
    assert captured["data"]["calibration"]["method"] == "temperature_scaling"
    assert captured["data"]["modalities"]["sequence"]["sourceArtifact"].endswith("feature_config.json")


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
        idempotencyKey="test-request-key",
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


def test_reviewer_invitation_is_hashed_reviewer_only_and_never_grants_release_authority(monkeypatch):
    import app

    workspace = _Workspace({"reviewerInvitations": _Collection()})
    monkeypatch.setattr(app, "workspace_ref", lambda workspace_id: workspace)
    monkeypatch.setattr(app, "member_ref", lambda workspace_id, uid: _Document(uid, _Snapshot({"role": "owner"}, uid)))
    audit_actions = []
    monkeypatch.setattr(app, "write_audit", lambda workspace_id, user, action, resource_type, resource_id, metadata=None: audit_actions.append(action))
    result = app.create_reviewer_invitation("workspace-1", app.CreateReviewerInvitation(email="reviewer@example.invalid", expiresInDays=7), app.Principal(uid="owner-1"))
    stored = workspace.collections["reviewerInvitations"].created[0].writes[0][1]
    assert result["role"] == "reviewer"
    assert result["acceptanceCode"] not in str(stored)
    assert stored["codeHash"] == app.invitation_code_hash(result["acceptanceCode"])
    assert stored["clinicalReleaseAuthority"] is False
    assert audit_actions == ["reviewer_invitation.created"]


def test_reviewer_invitation_and_contact_contracts_reject_privilege_or_missing_consent():
    import app
    from pydantic import ValidationError

    try:
        app.CreateReviewerInvitation(email="reviewer@example.invalid", role="admin")
        assert False, "reviewer invitations must not support privileged roles"
    except ValidationError:
        pass
    try:
        app.OrganizationContactRequest(organization="Northstar", name="Research lead", email="lead@example.invalid", message="We would like to discuss a controlled research workspace for our team.", consent=False)
        assert False, "organization contact requests require explicit consent"
    except ValidationError:
        pass


def test_authenticated_contact_request_records_creator_and_governed_audit_action(monkeypatch):
    from starlette.requests import Request
    import app

    contact_requests = _Collection()
    monkeypatch.setattr(app, "organization_contact_requests_ref", lambda: contact_requests)
    audit_actions = []
    monkeypatch.setattr(app, "write_contact_request_audit", lambda request_id, user, action: audit_actions.append((request_id, user.uid, action)))
    payload = app.OrganizationContactRequest(organization="Northstar Research", name="Research Lead", email="lead@example.invalid", message="We would like to discuss a controlled evidence-review workspace for our research team.", consent=True)
    request = Request({"type": "http", "method": "POST", "path": "/v1/contact-requests", "headers": [], "client": ("127.0.0.1", 5000)})
    result = app.create_organization_contact_request(payload, request, app.Principal(uid="contact-user"))
    stored = contact_requests.created[0].writes[0][1]
    assert result["received"] is True
    assert stored["createdByUid"] == "contact-user"
    assert audit_actions == [(result["requestId"], "contact-user", "contact_request.created")]


def test_created_case_returns_its_saved_note_and_retention_for_immediate_client_rendering(monkeypatch):
    import app

    workspace = _Workspace({"cases": _Collection()})
    monkeypatch.setattr(app, "workspace_ref", lambda workspace_id: workspace)
    monkeypatch.setattr(app, "member_ref", lambda workspace_id, uid: _Document(uid, _Snapshot({"role": "owner"}, uid)))
    monkeypatch.setattr(app, "write_audit", lambda *args, **kwargs: None)

    created = app.create_case(
        "workspace-1",
        app.CreateCase(name="Verification case", description="No clinical data.", retentionDays=30),
        app.Principal(uid="owner-1"),
    )

    assert created["description"] == "No clinical data."
    assert created["retentionDays"] == 30
    stored = workspace.collections["cases"].created[0].writes[0][1]
    assert stored["description"] == "No clinical data."
    assert stored["retentionDays"] == 30


def test_contact_request_triage_fails_closed_without_a_matching_reviewer(monkeypatch):
    import app

    monkeypatch.delenv("CONTACT_REQUEST_REVIEWER_UIDS", raising=False)
    try:
        app.list_organization_contact_requests(app.Principal(uid="unlisted-user"))
        assert False, "organization-contact triage must fail closed without a configured reviewer"
    except app.HTTPException as exc:
        assert exc.status_code == 403

    monkeypatch.setenv("CONTACT_REQUEST_REVIEWER_UIDS", "designated-user")
    try:
        app.list_organization_contact_requests(app.Principal(uid="unlisted-user"))
        assert False, "an unlisted user must not review organization contacts"
    except app.HTTPException as exc:
        assert exc.status_code == 403


def test_designated_contact_reviewer_can_list_and_update_request_status(monkeypatch):
    import app

    class ContactRequests:
        def __init__(self):
            self.document_record = _Document("request-1", _Snapshot({"organization": "Northstar", "status": "received"}, "request-1"))

        def order_by(self, *args, **kwargs):
            return self

        def limit(self, *args, **kwargs):
            return self

        def stream(self):
            return [self.document_record.snapshot]

        def document(self, identifier):
            assert identifier == "request-1"
            return self.document_record

    contact_requests = ContactRequests()
    audit_actions = []
    monkeypatch.setenv("CONTACT_REQUEST_REVIEWER_UIDS", "designated-user")
    monkeypatch.setattr(app, "organization_contact_requests_ref", lambda: contact_requests)
    monkeypatch.setattr(app, "write_contact_request_audit", lambda request_id, user, action: audit_actions.append((request_id, user.uid, action)))

    reviewer = app.Principal(uid="designated-user")
    listed = app.list_organization_contact_requests(reviewer)
    updated = app.update_organization_contact_request("request-1", app.ContactRequestStatusUpdate(status="reviewed"), reviewer)

    assert listed["requests"][0]["organization"] == "Northstar"
    assert updated == {"requestId": "request-1", "status": "reviewed"}
    assert contact_requests.document_record.writes[-1][1]["reviewedByUid"] == "designated-user"
    assert audit_actions == [("request-1", "designated-user", "contact_request.reviewed")]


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


def test_governance_routes_require_firebase_identity():
    from fastapi.testclient import TestClient
    import app

    client = TestClient(app.app)
    paths = [
        ("get", "/v1/workspaces/ws/analyses/analysis/export"),
        ("delete", "/v1/workspaces/ws/cases/case"),
        ("get", "/v1/workspaces/ws/audit-events"),
        ("post", "/v1/workspaces/ws/retention/execute"),
        ("post", "/v1/contact-requests"),
    ]
    for method, path in paths:
        response = getattr(client, method)(path)
        assert response.status_code == 401, (method, path, response.text)


class _Snapshot:
    def __init__(self, data=None, identifier="event-1"):
        self._data = data or {}
        self.id = identifier
        self.exists = data is not None

    def to_dict(self):
        return self._data


class _Document:
    def __init__(self, identifier, snapshot=None):
        self.id = identifier
        self.snapshot = snapshot or _Snapshot(identifier=identifier)
        self.writes = []

    def get(self):
        return self.snapshot

    def set(self, data, **kwargs):
        self.writes.append(("set", data, kwargs))

    def update(self, data):
        self.writes.append(("update", data, {}))

    def delete(self):
        self.writes.append(("delete", {}, {}))


class _Collection:
    def __init__(self, documents=None, default_snapshot=None):
        self.documents = documents or {}
        self.default_snapshot = default_snapshot
        self.created = []

    def document(self, identifier=None):
        if identifier is None:
            identifier = f"generated-{len(self.created) + 1}"
            document = _Document(identifier)
            self.created.append(document)
            return document
        return self.documents.get(identifier, _Document(identifier, self.default_snapshot or _Snapshot(identifier=identifier)))

    def where(self, *args, **kwargs):
        return self

    def order_by(self, *args, **kwargs):
        return self

    def limit(self, *args, **kwargs):
        return self

    def stream(self):
        return list(self.documents.values())


class _Workspace:
    def __init__(self, collections):
        self.collections = collections

    def collection(self, name):
        return self.collections.setdefault(name, _Collection())


def test_authenticated_export_and_audit_use_scoped_mock_boundary(monkeypatch):
    import app

    user = app.Principal(uid="reviewer-1")
    analysis = _Snapshot({"analysisId": "analysis-1", "modelRelease": "release-1"}, "analysis-1")
    audit_event = _Snapshot({"action": "analysis.exported", "metadata": {"exportFormat": "json"}}, "event-1")
    workspace = _Workspace({"analyses": _Collection({"analysis-1": _Document("analysis-1", analysis)}), "auditEvents": _Collection({"event-1": audit_event})})
    monkeypatch.setattr(app, "workspace_ref", lambda workspace_id: workspace)
    monkeypatch.setattr(app, "member_ref", lambda workspace_id, uid: _Document(uid, _Snapshot({"role": "reviewer"}, uid)))

    exported = app.export_analysis("workspace-1", "analysis-1", user)
    listed = app.list_audit_events("workspace-1", user)
    assert exported["exportId"].startswith("generated-")
    assert listed["events"][0]["metadata"] == {"exportFormat": "json"}
    assert "firebaseToken" not in listed["events"][0]["metadata"]


def test_authenticated_export_and_delete_return_not_found_or_delete_contract(monkeypatch):
    import app

    user = app.Principal(uid="owner-1")
    missing_workspace = _Workspace({"analyses": _Collection(default_snapshot=_Snapshot(None, "missing"))})
    monkeypatch.setattr(app, "workspace_ref", lambda workspace_id: missing_workspace)
    monkeypatch.setattr(app, "member_ref", lambda workspace_id, uid: _Document(uid, _Snapshot({"role": "owner"}, uid)))
    try:
        app.export_analysis("workspace-1", "missing", user)
        assert False, "missing analysis should raise"
    except app.HTTPException as exc:
        assert exc.status_code == 404

    case = _Snapshot({"name": "case"}, "case-1")
    workspace = _Workspace({"cases": _Collection({"case-1": _Document("case-1", case)}), "analyses": _Collection(), "deletions": _Collection()})
    monkeypatch.setattr(app, "workspace_ref", lambda workspace_id: workspace)
    deleted = app.delete_case("workspace-1", "case-1", user)
    assert deleted["deleted"] is True
    assert deleted["deletedAnalysisCount"] == 0
    assert workspace.collections["deletions"].created[0].writes[0][1]["status"] == "requested"
