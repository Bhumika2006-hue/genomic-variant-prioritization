"""Run a disposable authenticated Locus production smoke test.

Required environment variables:
  LOCUS_SMOKE_BACKEND_URL
  LOCUS_SMOKE_FRONTEND_ORIGIN
  LOCUS_SMOKE_FIREBASE_WEB_API_KEY
  LOCUS_SMOKE_FIREBASE_ADMIN_CREDENTIALS_JSON
"""
from __future__ import annotations

import json
import os
import sys
import time
import uuid

import firebase_admin
import requests
from firebase_admin import auth, credentials


def required(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"{name} is required.")
    return value


def main() -> None:
    backend = required("LOCUS_SMOKE_BACKEND_URL").rstrip("/")
    frontend_origin = required("LOCUS_SMOKE_FRONTEND_ORIGIN").rstrip("/")
    api_key = required("LOCUS_SMOKE_FIREBASE_WEB_API_KEY")
    service_account = json.loads(required("LOCUS_SMOKE_FIREBASE_ADMIN_CREDENTIALS_JSON"))
    if not firebase_admin._apps:
        firebase_admin.initialize_app(credentials.Certificate(service_account))

    summary: dict[str, object] = {"backend": backend, "frontendOrigin": frontend_origin}
    health = requests.get(f"{backend}/health", timeout=60)
    health.raise_for_status()
    summary["health"] = health.json().get("status")

    preflight = requests.options(
        f"{backend}/v1/workspaces",
        headers={"Origin": frontend_origin, "Access-Control-Request-Method": "POST", "Access-Control-Request-Headers": "x-locus-id-token,content-type"},
        timeout=60,
    )
    if preflight.status_code >= 400 or preflight.headers.get("access-control-allow-origin") != frontend_origin:
        raise RuntimeError("Production CORS does not allow the configured frontend origin.")
    summary["corsStatus"] = preflight.status_code

    email = f"locus-smoke-{uuid.uuid4().hex[:16]}@example.invalid"
    password = f"Locus-{uuid.uuid4().hex}!"
    signup = requests.post(
        f"https://identitytoolkit.googleapis.com/v1/accounts:signUp?key={api_key}",
        json={"email": email, "password": password, "returnSecureToken": True},
        timeout=60,
    )
    signup.raise_for_status()
    identity = signup.json()
    uid = identity["localId"]
    auth.verify_id_token(identity["idToken"])
    headers = {"X-Locus-Id-Token": f"Bearer {identity['idToken']}", "Content-Type": "application/json"}

    try:
        workspace_response = requests.post(f"{backend}/v1/workspaces", headers=headers, json={"name": "Locus deployment smoke test"}, timeout=60)
        workspace_response.raise_for_status()
        workspace_id = workspace_response.json()["id"]
        summary["workspaceCreated"] = True

        listed = requests.get(f"{backend}/v1/workspaces", headers=headers, timeout=60)
        listed.raise_for_status()
        summary["workspaceListed"] = any(item.get("id") == workspace_id for item in listed.json().get("workspaces", []))

        case_response = requests.post(f"{backend}/v1/workspaces/{workspace_id}/cases", headers=headers, json={"name": "Synthetic deployment smoke case", "description": "No clinical data. Automatically deleted.", "retentionDays": 1}, timeout=60)
        case_response.raise_for_status()
        case_id = case_response.json()["id"]
        summary["caseCreated"] = True

        analysis_response = requests.post(
            f"{backend}/v1/analyses",
            headers=headers,
            json={"contractVersion": "1.0", "workspaceId": workspace_id, "caseId": case_id, "idempotencyKey": str(uuid.uuid4()), "variants": [{"gene": "SMOKEGENE", "transcript": "NM_000001.1", "proteinPosition": 42, "referenceAminoAcid": "R", "alternateAminoAcid": "W", "genomeBuild": "GRCh38"}], "hpoTerms": ["HP:0001250"]},
            timeout=60,
        )
        analysis_response.raise_for_status()
        analysis_id = analysis_response.json()["analysisId"]
        summary["analysisQueued"] = analysis_response.json().get("status") == "queued"

        result = None
        for _ in range(20):
            status_response = requests.get(f"{backend}/v1/workspaces/{workspace_id}/analyses/{analysis_id}", headers=headers, timeout=60)
            status_response.raise_for_status()
            result = status_response.json()
            if result.get("status") in {"succeeded", "failed"}:
                break
            time.sleep(3)
        if not result or result.get("status") != "succeeded":
            raise RuntimeError(f"Analysis did not succeed: {result.get('status') if result else 'unavailable'}")
        summary["analysisSucceeded"] = True
        summary["expertReviewRequired"] = result.get("expertReviewRequired") is True
        summary["modelReleasePresent"] = bool(result.get("modelRelease"))

        exported = requests.get(f"{backend}/v1/workspaces/{workspace_id}/analyses/{analysis_id}/export", headers=headers, timeout=60)
        exported.raise_for_status()
        summary["exportCreated"] = bool(exported.json().get("exportId"))

        audited = requests.get(f"{backend}/v1/workspaces/{workspace_id}/audit-events", headers=headers, timeout=60)
        audited.raise_for_status()
        summary["auditActionCount"] = len(audited.json().get("events", []))

        deleted = requests.delete(f"{backend}/v1/workspaces/{workspace_id}/cases/{case_id}", headers=headers, timeout=60)
        deleted.raise_for_status()
        summary["caseDeleted"] = deleted.json().get("deleted") is True
    finally:
        auth.delete_user(uid)
        summary["temporaryUserDeleted"] = True

    print(json.dumps(summary, sort_keys=True))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(json.dumps({"smokeTestFailed": type(exc).__name__, "message": str(exc)[:400]}))
        sys.exit(1)
