"""Print non-secret endpoint metadata for the configured private Hugging Face Space."""
import json
import os
from huggingface_hub import HfApi


def main() -> None:
    api = HfApi(token=os.environ["HF_TOKEN"])
    space = api.space_info(repo_id=os.environ["HF_SPACE_REPO_ID"])
    print(json.dumps({"id": space.id, "private": space.private, "sha": space.sha, "runtime": str(space.runtime), "url": f"https://huggingface.co/spaces/{space.id}"}, default=str))


if __name__ == "__main__":
    main()
