from datetime import datetime, timezone
from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from .config import Settings, get_settings
from .models import AnalysisResponse, AuditEvent, CreateAnalysisRequest, CreateCaseRequest, CreateWorkspaceRequest, SafetyNotice
from .repository import FirestoreRepository
from .security import Principal, get_principal, initialize_firebase


def get_repository(settings: Settings = Depends(get_settings)) -> FirestoreRepository:
    initialize_firebase(settings)
    return FirestoreRepository()


app = FastAPI(title="Locus Orchestrator API", version="1.0.0", docs_url=None, redoc_url=None)
settings = get_settings()
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins, allow_credentials=False, allow_methods=["GET", "POST", "DELETE"], allow_headers=["Authorization", "Content-Type"])


@app.get("/health")
def health(settings: Settings = Depends(get_settings)) -> dict:
    return {"status": "ok", "service": "orchestrator", "firebaseProjectId": settings.firebase_project_id}


@app.post("/v1/workspaces", status_code=status.HTTP_201_CREATED)
def create_workspace(request: CreateWorkspaceRequest, principal: Principal = Depends(get_principal), repository: FirestoreRepository = Depends(get_repository)) -> dict:
    return repository.create_workspace(principal, request)


@app.get("/v1/workspaces")
def list_workspaces(principal: Principal = Depends(get_principal), repository: FirestoreRepository = Depends(get_repository)) -> dict:
    return {"workspaces": repository.list_workspaces(principal)}


@app.post("/v1/workspaces/{workspace_id}/cases", status_code=status.HTTP_201_CREATED)
def create_case(workspace_id: str, request: CreateCaseRequest, principal: Principal = Depends(get_principal), repository: FirestoreRepository = Depends(get_repository)) -> dict:
    try:
        return repository.create_case(workspace_id, principal, request)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail="You do not have permission to create a case in this workspace.") from exc


@app.get("/v1/workspaces/{workspace_id}/cases")
def list_cases(workspace_id: str, principal: Principal = Depends(get_principal), repository: FirestoreRepository = Depends(get_repository)) -> dict:
    try:
        return {"cases": repository.list_cases(workspace_id, principal)}
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail="You do not have permission to access cases in this workspace.") from exc


@app.post("/v1/analyses", response_model=AnalysisResponse, status_code=status.HTTP_202_ACCEPTED)
def create_analysis(request: CreateAnalysisRequest, principal: Principal = Depends(get_principal), repository: FirestoreRepository = Depends(get_repository)) -> AnalysisResponse:
    try:
        created = repository.submit_analysis(principal, request)
        repository.write_audit(AuditEvent(action="analysis.submitted", actor_uid=principal.uid, workspace_id=request.workspace_id, resource_type="analysis", resource_id=created["analysisId"], created_at=datetime.now(timezone.utc), metadata={"variantCount": len(request.variants), "hpoTermCount": len(request.hpo_terms), "idempotentReuse": not created["created"]}))
        return AnalysisResponse(analysis_id=created["analysisId"], status="queued", created_at=datetime.now(timezone.utc), safety=SafetyNotice())
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail="You do not have permission to submit this analysis.") from exc
    except LookupError as exc:
        raise HTTPException(status_code=404, detail="The requested case does not exist in this workspace.") from exc


@app.get("/v1/workspaces/{workspace_id}/analyses/{analysis_id}", response_model=AnalysisResponse)
def get_analysis(workspace_id: str, analysis_id: str, principal: Principal = Depends(get_principal), repository: FirestoreRepository = Depends(get_repository)) -> AnalysisResponse:
    try:
        analysis = repository.get_analysis(workspace_id, analysis_id, principal)
        return AnalysisResponse(analysis_id=analysis_id, status=analysis["status"], created_at=analysis["createdAt"], model_release=analysis.get("modelRelease"), dataset_release=analysis.get("datasetRelease"), result=analysis.get("result"), error_code=analysis.get("errorCode"))
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail="You do not have permission to access this analysis.") from exc
    except LookupError as exc:
        raise HTTPException(status_code=404, detail="The requested analysis does not exist.") from exc
