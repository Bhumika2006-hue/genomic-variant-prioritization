"""Configure a private Docker Space with an immutable model release and server-only secrets."""
from __future__ import annotations

import json
import os

from huggingface_hub import HfApi


def required(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise SystemExit(f"{name} must be supplied through the secure environment.")
    return value


def main() -> None:
    token = required("HF_TOKEN")
    model_repo = required("HF_MODEL_REPO_ID")
    space_repo = required("HF_SPACE_REPO_ID")
    release_id = required("HF_MODEL_RELEASE_ID")
    dataset_release = required("DATASET_RELEASE_ID")
    interservice_secret = required("ORCHESTRATOR_TO_INFERENCE_SECRET")
    firebase_project_id = required("FIREBASE_PROJECT_ID")
    firebase_admin_credentials = required("FIREBASE_ADMIN_CREDENTIALS_JSON")
    cors_origins = required("CORS_ORIGINS")
    api = HfApi(token=token)
    revision = api.model_info(model_repo).sha
    api.add_space_secret(repo_id=space_repo, key="HF_TOKEN", value=token)
    api.add_space_secret(repo_id=space_repo, key="ORCHESTRATOR_TO_INFERENCE_SECRET", value=interservice_secret)
    api.add_space_secret(repo_id=space_repo, key="FIREBASE_ADMIN_CREDENTIALS_JSON", value=firebase_admin_credentials)
    for key, value in {
        "HF_MODEL_REPO_ID": model_repo,
        "HF_MODEL_REVISION": revision,
        "HF_MODEL_RELEASE_PATH": f"releases/{release_id}",
        "DATASET_RELEASE_ID": dataset_release,
        "NORMALIZATION_VERSION": "1.0",
        "FIREBASE_PROJECT_ID": firebase_project_id,
        "FIRESTORE_DATABASE_ID": os.getenv("FIRESTORE_DATABASE_ID", "default"),
        "CORS_ORIGINS": cors_origins,
    }.items():
        api.add_space_variable(repo_id=space_repo, key=key, value=value)
    print(json.dumps({"spaceRepo": space_repo, "modelRepo": model_repo, "modelRevision": revision, "modelReleasePath": f"releases/{release_id}", "datasetRelease": dataset_release}, indent=2))


if __name__ == "__main__":
    main()
