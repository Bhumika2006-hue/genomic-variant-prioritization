"""Synchronize only the inference service directory to a private Hugging Face Space."""
import os
from pathlib import Path
from huggingface_hub import HfApi


def main() -> None:
    token = os.environ["HF_SPACE_TOKEN"]
    repo_id = os.environ["HF_SPACE_REPO_ID"]
    source = Path(__file__).resolve().parents[1]
    api = HfApi(token=token)
    api.upload_folder(repo_id=repo_id, repo_type="space", folder_path=str(source), ignore_patterns=["tests/**", "scripts/**", "__pycache__/**", ".pytest_cache/**"], commit_message=f"Sync inference service from {os.environ.get('GITHUB_SHA', 'local')[:12]}")


if __name__ == "__main__":
    main()

