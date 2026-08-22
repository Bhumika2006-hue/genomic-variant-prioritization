import json
from dataclasses import dataclass
from functools import lru_cache
from fastapi import Depends, HTTPException, Request, status
from firebase_admin import _apps, auth, credentials, initialize_app
from .config import Settings, get_settings


@dataclass(frozen=True)
class Principal:
    uid: str
    email: str | None
    display_name: str | None


@lru_cache
def initialize_firebase(settings: Settings) -> None:
    if _apps:
        return
    if settings.firebase_admin_credentials_json:
        payload = json.loads(settings.firebase_admin_credentials_json)
        initialize_app(credentials.Certificate(payload), {"projectId": settings.firebase_project_id})
    else:
        initialize_app(options={"projectId": settings.firebase_project_id})


async def get_principal(request: Request, settings: Settings = Depends(get_settings)) -> Principal:
    authorization = request.headers.get("authorization", "")
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="A Firebase ID token is required.")
    initialize_firebase(settings)
    try:
        decoded = auth.verify_id_token(authorization.removeprefix("Bearer "), check_revoked=True)
    except Exception as exc:  # Firebase errors deliberately remain redacted.
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="The Firebase ID token was not accepted.") from exc
    return Principal(uid=decoded["uid"], email=decoded.get("email"), display_name=decoded.get("name"))

