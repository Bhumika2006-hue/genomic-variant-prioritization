from pathlib import Path
from huggingface_hub import HfApi
from .release import ReleaseManifest


def publish_private_release(repo_id: str, release_directory: Path, manifest: ReleaseManifest, token: str) -> str:
    """Publish a validated immutable release folder to a private Hugging Face model repository."""
    manifest.assert_release_ready()
    api = HfApi(token=token)
    api.create_repo(repo_id=repo_id, repo_type="model", private=True, exist_ok=True)
    release_path = f"releases/{manifest.release_id}"
    api.upload_folder(repo_id=repo_id, repo_type="model", folder_path=str(release_directory), path_in_repo=release_path, commit_message=f"Publish validated release {manifest.release_id}")
    return f"{repo_id}@{release_path}"


def publish_private_dataset(repo_id: str, dataset_directory: Path, token: str, revision_message: str) -> None:
    api = HfApi(token=token)
    api.create_repo(repo_id=repo_id, repo_type="dataset", private=True, exist_ok=True)
    api.upload_folder(repo_id=repo_id, repo_type="dataset", folder_path=str(dataset_directory), commit_message=revision_message)

