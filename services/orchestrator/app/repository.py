from datetime import datetime, timezone
from firebase_admin import firestore
from google.cloud.firestore_v1.base_query import FieldFilter
from google.cloud.firestore_v1.transaction import Transaction
from .models import AnalysisStatus, AuditEvent, CreateAnalysisRequest, CreateCaseRequest, CreateWorkspaceRequest, Role
from .security import Principal


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class FirestoreRepository:
    def __init__(self) -> None:
        self.client = firestore.client()

    def _member_ref(self, workspace_id: str, uid: str):
        return self.client.collection("workspaces").document(workspace_id).collection("members").document(uid)

    def require_role(self, workspace_id: str, principal: Principal, allowed: set[Role]) -> dict:
        snapshot = self._member_ref(workspace_id, principal.uid).get()
        if not snapshot.exists:
            raise PermissionError("workspace membership is required")
        member = snapshot.to_dict() or {}
        if Role(member.get("role")) not in allowed:
            raise PermissionError("the assigned role does not permit this action")
        return member

    def create_workspace(self, principal: Principal, request: CreateWorkspaceRequest) -> dict:
        now = utc_now()
        workspace_ref = self.client.collection("workspaces").document()
        workspace_ref.set({"name": request.name, "ownerUid": principal.uid, "createdAt": now, "updatedAt": now})
        self._member_ref(workspace_ref.id, principal.uid).set({"uid": principal.uid, "role": Role.OWNER.value, "email": principal.email, "createdAt": now})
        self.write_audit(AuditEvent(action="workspace.created", actor_uid=principal.uid, workspace_id=workspace_ref.id, resource_type="workspace", resource_id=workspace_ref.id, created_at=now))
        return {"id": workspace_ref.id, "name": request.name, "role": Role.OWNER.value}

    def list_workspaces(self, principal: Principal) -> list[dict]:
        memberships = self.client.collection_group("members").where(filter=FieldFilter("uid", "==", principal.uid))
        output: list[dict] = []
        for membership in memberships.stream():
            if membership.id != principal.uid:
                continue
            parent = membership.reference.parent.parent
            workspace = parent.get()
            if workspace.exists:
                output.append({"id": parent.id, **(workspace.to_dict() or {}), "role": (membership.to_dict() or {}).get("role")})
        return output

    def create_case(self, workspace_id: str, principal: Principal, request: CreateCaseRequest) -> dict:
        self.require_role(workspace_id, principal, {Role.OWNER, Role.ADMIN, Role.ANALYST})
        now = utc_now()
        case_ref = self.client.collection("workspaces").document(workspace_id).collection("cases").document()
        case_ref.set({"name": request.name, "description": request.description, "retentionDays": request.retention_days, "createdByUid": principal.uid, "createdAt": now, "updatedAt": now, "status": "draft"})
        self.write_audit(AuditEvent(action="case.created", actor_uid=principal.uid, workspace_id=workspace_id, resource_type="case", resource_id=case_ref.id, created_at=now))
        return {"id": case_ref.id, "name": request.name, "status": "draft"}

    def list_cases(self, workspace_id: str, principal: Principal) -> list[dict]:
        self.require_role(workspace_id, principal, {Role.OWNER, Role.ADMIN, Role.ANALYST, Role.REVIEWER})
        output: list[dict] = []
        for snapshot in self.client.collection("workspaces").document(workspace_id).collection("cases").order_by("updatedAt", direction=firestore.Query.DESCENDING).stream():
            output.append({"id": snapshot.id, **(snapshot.to_dict() or {})})
        return output

    def submit_analysis(self, principal: Principal, request: CreateAnalysisRequest) -> dict:
        self.require_role(request.workspace_id, principal, {Role.OWNER, Role.ADMIN, Role.ANALYST})
        case_ref = self.client.collection("workspaces").document(request.workspace_id).collection("cases").document(request.case_id)
        case = case_ref.get()
        if not case.exists:
            raise LookupError("case not found in workspace")
        analyses = self.client.collection("workspaces").document(request.workspace_id).collection("analyses")
        idempotency_ref = analyses.document(f"idempotency-{request.idempotency_key}")
        transaction = self.client.transaction()
        return self._create_analysis_transaction(transaction, idempotency_ref, analyses, request, principal)

    @firestore.transactional
    def _create_analysis_transaction(self, transaction: Transaction, idempotency_ref, analyses, request: CreateAnalysisRequest, principal: Principal) -> dict:
        current = idempotency_ref.get(transaction=transaction)
        if current.exists:
            return {"analysisId": (current.to_dict() or {})["analysisId"], "created": False}
        analysis_ref = analyses.document()
        now = utc_now()
        document = {"status": AnalysisStatus.QUEUED.value, "caseId": request.case_id, "createdByUid": principal.uid, "createdAt": now, "updatedAt": now, "request": request.model_dump(by_alias=True), "contractVersion": request.contract_version, "attempts": 0, "expertReviewRequired": True}
        transaction.set(analysis_ref, document)
        transaction.set(idempotency_ref, {"analysisId": analysis_ref.id, "createdAt": now})
        return {"analysisId": analysis_ref.id, "created": True}

    def get_analysis(self, workspace_id: str, analysis_id: str, principal: Principal) -> dict:
        self.require_role(workspace_id, principal, {Role.OWNER, Role.ADMIN, Role.ANALYST, Role.REVIEWER})
        snapshot = self.client.collection("workspaces").document(workspace_id).collection("analyses").document(analysis_id).get()
        if not snapshot.exists:
            raise LookupError("analysis not found")
        return {"id": snapshot.id, **(snapshot.to_dict() or {})}

    def claim_queued_analysis(self) -> tuple[str, str, dict] | None:
        for workspace in self.client.collection("workspaces").stream():
            query = workspace.reference.collection("analyses").where(filter=FieldFilter("status", "==", AnalysisStatus.QUEUED.value)).order_by("createdAt").limit(1)
            for candidate in query.stream():
                transaction = self.client.transaction()
                claimed = self._claim_analysis_transaction(transaction, candidate.reference)
                if claimed:
                    return workspace.id, candidate.id, claimed
        return None

    @firestore.transactional
    def _claim_analysis_transaction(self, transaction: Transaction, analysis_ref) -> dict | None:
        snapshot = analysis_ref.get(transaction=transaction)
        document = snapshot.to_dict() if snapshot.exists else None
        if not document or document.get("status") != AnalysisStatus.QUEUED.value:
            return None
        transaction.update(analysis_ref, {"status": AnalysisStatus.RUNNING.value, "updatedAt": utc_now(), "attempts": int(document.get("attempts", 0)) + 1})
        return document

    def complete_analysis(self, workspace_id: str, analysis_id: str, result: dict) -> None:
        self.client.collection("workspaces").document(workspace_id).collection("analyses").document(analysis_id).update({"status": AnalysisStatus.SUCCEEDED.value, "result": result, "modelRelease": result.get("modelRelease"), "datasetRelease": result.get("datasetRelease"), "updatedAt": utc_now()})

    def fail_analysis(self, workspace_id: str, analysis_id: str, error_code: str) -> None:
        self.client.collection("workspaces").document(workspace_id).collection("analyses").document(analysis_id).update({"status": AnalysisStatus.FAILED.value, "errorCode": error_code, "updatedAt": utc_now()})

    def write_audit(self, event: AuditEvent) -> None:
        self.client.collection("workspaces").document(event.workspace_id).collection("auditEvents").document().set(event.model_dump())
