import asyncio
import logging
from .config import get_settings
from .inference_client import InferenceClient
from .repository import FirestoreRepository
from .security import initialize_firebase

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
logger = logging.getLogger("locus.worker")


async def run() -> None:
    settings = get_settings()
    initialize_firebase(settings)
    repository = FirestoreRepository()
    inference = InferenceClient(settings)
    while True:
        claimed = repository.claim_queued_analysis()
        if not claimed:
            await asyncio.sleep(settings.worker_poll_seconds)
            continue
        workspace_id, analysis_id, document = claimed
        try:
            result = await inference.infer(workspace_id, analysis_id, document["request"])
            repository.complete_analysis(workspace_id, analysis_id, result)
            logger.info("analysis.completed workspace=%s analysis=%s", workspace_id, analysis_id)
        except Exception:
            repository.fail_analysis(workspace_id, analysis_id, "INFERENCE_UNAVAILABLE")
            logger.exception("analysis.failed workspace=%s analysis=%s", workspace_id, analysis_id)


if __name__ == "__main__":
    asyncio.run(run())

