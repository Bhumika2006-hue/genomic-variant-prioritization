from datetime import datetime, timezone
import pytest
from locus_ml.release import Artifact, Metrics, ReleaseManifest


def release_manifest(split_protocol: str = "leave-one-gene-out") -> ReleaseManifest:
    return ReleaseManifest(release_id="locus-2026-0001", created_at=datetime.now(timezone.utc), git_revision="abcdef1", dataset_release="dataset-2026-01", split_protocol=split_protocol, calibration_method="isotonic", random_seeds=[7], hyperparameters={"learning_rate": 0.001}, metrics=Metrics(auroc=0.8, auprc=0.6, expected_calibration_error=0.04, brier_score=0.12), artifacts=[Artifact(path="model.safetensors", sha256="a" * 64, kind="checkpoint"), Artifact(path="calibration.json", sha256="b" * 64, kind="calibration"), Artifact(path="features.json", sha256="c" * 64, kind="feature_config")])


def test_release_requires_gene_or_family_held_out_protocol():
    with pytest.raises(ValueError):
        release_manifest("random split").assert_release_ready()


def test_release_requires_checkpoint_calibration_and_feature_configuration():
    release_manifest().assert_release_ready()

