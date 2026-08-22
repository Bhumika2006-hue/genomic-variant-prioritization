import hashlib
import hmac
import json
import time
import httpx
from .config import Settings


class InferenceClient:
    def __init__(self, settings: Settings) -> None:
        self.base_url = str(settings.inference_base_url).rstrip("/")
        self.secret = settings.orchestrator_to_inference_secret.encode()

    async def infer(self, workspace_id: str, analysis_id: str, payload: dict) -> dict:
        timestamp = str(int(time.time()))
        body = json.dumps({"workspaceId": workspace_id, "analysisId": analysis_id, "payload": payload}, sort_keys=True, separators=(",", ":"))
        signature = hmac.new(self.secret, f"{timestamp}.{body}".encode(), hashlib.sha256).hexdigest()
        async with httpx.AsyncClient(timeout=httpx.Timeout(120.0, connect=10.0)) as client:
            response = await client.post(f"{self.base_url}/internal/v1/infer", content=body, headers={"content-type": "application/json", "x-request-timestamp": timestamp, "x-request-signature": signature})
            response.raise_for_status()
            return response.json()

