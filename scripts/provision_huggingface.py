"""Create the private Hugging Face repositories required by the Locus release workflow."""
import json
import os
from huggingface_hub import HfApi


def main() -> None:
    token = os.environ["HF_TOKEN"]
    api = HfApi(token=token)
    identity = api.whoami()
    namespace = os.environ.get("HF_NAMESPACE") or identity["name"]
    repositories = [
        (f"{namespace}/locus-variant-prioritization-model", "model", None),
        (f"{namespace}/locus-variant-prioritization-data", "dataset", None),
        (f"{namespace}/locus-variant-prioritization-inference", "space", "docker"),
    ]
    output: list[dict[str, str]] = []
    for repo_id, repo_type, space_sdk in repositories:
        result = api.create_repo(repo_id=repo_id, repo_type=repo_type, private=True, exist_ok=True, space_sdk=space_sdk)
        output.append({"repoId": repo_id, "repoType": repo_type, "url": str(result)})
    print(json.dumps({"namespace": namespace, "repositories": output}, indent=2))


if __name__ == "__main__":
    main()
