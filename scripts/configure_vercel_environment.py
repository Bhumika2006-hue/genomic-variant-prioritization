"""Configure Vercel build-time variables without committing values to the repository."""
import json
import os
from urllib import request


PUBLIC_KEYS = [
    "VITE_FIREBASE_API_KEY",
    "VITE_FIREBASE_AUTH_DOMAIN",
    "VITE_FIREBASE_PROJECT_ID",
    "VITE_FIREBASE_STORAGE_BUCKET",
    "VITE_FIREBASE_MESSAGING_SENDER_ID",
    "VITE_FIREBASE_APP_ID",
    "VITE_FIREBASE_MEASUREMENT_ID",
    "VITE_ORCHESTRATOR_BASE_URL",
]


def configure(key: str, value: str, project_id: str, team_id: str, token: str) -> None:
    body = json.dumps({"key": key, "value": value, "type": "encrypted", "target": ["production", "preview"]}).encode()
    endpoint = f"https://api.vercel.com/v10/projects/{project_id}/env?teamId={team_id}"
    request_data = request.Request(endpoint, data=body, method="POST", headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
    with request.urlopen(request_data, timeout=30) as response:
        if response.status not in {200, 201}:
            raise RuntimeError(f"Vercel rejected {key} with HTTP {response.status}")


def main() -> None:
    token = os.environ["VERCEL_TOKEN"]
    project_id = os.environ["VERCEL_PROJECT_ID"]
    team_id = os.environ["VERCEL_TEAM_ID"]
    for key in PUBLIC_KEYS:
        value = os.environ.get(key)
        if not value:
            raise SystemExit(f"{key} is required for the Vercel frontend build.")
        configure(key, value, project_id, team_id, token)
    print(json.dumps({"configured": PUBLIC_KEYS, "projectId": project_id}))


if __name__ == "__main__":
    main()
