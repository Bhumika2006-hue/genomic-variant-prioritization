import json
import os
from huggingface_hub import HfApi


def main() -> None:
    token = os.environ["HF_TOKEN"]
    repo_id = os.environ["HF_SPACE_REPO_ID"]
    api = HfApi(token=token)
    api.update_repo_settings(repo_id=repo_id, repo_type="space", private=False)
    info = api.repo_info(repo_id=repo_id, repo_type="space", token=token)
    print(json.dumps({"repoId": repo_id, "private": getattr(info, "private", None), "url": f"https://huggingface.co/spaces/{repo_id}"}))


if __name__ == "__main__":
    main()
