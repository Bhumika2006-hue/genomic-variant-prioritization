"""Report a private Hugging Face Space runtime state using the provider SDK."""
import json
import os
from huggingface_hub import HfApi


def main() -> None:
    api = HfApi(token=os.environ["HF_TOKEN"])
    runtime = api.get_space_runtime(repo_id=os.environ["HF_SPACE_REPO_ID"])
    print(json.dumps({"stage": str(runtime.stage), "hardware": str(runtime.hardware), "requestedHardware": str(runtime.requested_hardware), "sleepTime": runtime.sleep_time}, default=str))


if __name__ == "__main__":
    main()
