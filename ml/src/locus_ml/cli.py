import argparse
import json
import os
from pathlib import Path
from .huggingface import publish_private_release
from .release import ReleaseManifest


def publish_release(args: argparse.Namespace) -> None:
    manifest = ReleaseManifest.model_validate_json(Path(args.manifest).read_text())
    token = os.environ.get("HF_TOKEN")
    if not token:
        raise SystemExit("HF_TOKEN must be supplied through a secret manager.")
    repo_id = args.repo_id or os.environ.get("HF_MODEL_REPO_ID")
    if not repo_id:
        raise SystemExit("Specify --repo-id or set HF_MODEL_REPO_ID.")
    print(publish_private_release(repo_id, Path(args.release_directory), manifest, token))


def verify_manifest(args: argparse.Namespace) -> None:
    manifest = ReleaseManifest.model_validate_json(Path(args.manifest).read_text())
    manifest.assert_release_ready()
    print(json.dumps(manifest.model_dump(mode="json"), sort_keys=True))


def main() -> None:
    parser = argparse.ArgumentParser(description="Locus reproducibility and release tooling")
    subparsers = parser.add_subparsers(required=True)
    publish = subparsers.add_parser("publish-release")
    publish.add_argument("--manifest", required=True)
    publish.add_argument("--release-directory", required=True)
    publish.add_argument("--repo-id")
    publish.set_defaults(func=publish_release)
    verify = subparsers.add_parser("verify-manifest")
    verify.add_argument("--manifest", required=True)
    verify.set_defaults(func=verify_manifest)
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()

