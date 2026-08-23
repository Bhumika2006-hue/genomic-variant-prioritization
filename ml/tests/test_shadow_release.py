import pytest

from locus_ml.shadow_release import ShadowFusionManifest


def valid_manifest() -> dict:
    required = (
        "fusion_checkpoint.pt",
        "sequence_ablation_checkpoint.pt",
        "fusion_calibration.json",
        "sequence_ablation_calibration.json",
        "feature_config.json",
        "training_metrics.json",
        "leakage_report.json",
        "promotion_gate.json",
    )
    return {
        "releaseId": "shadow-release-123",
        "createdAt": "2026-08-23T00:00:00+00:00",
        "architecture": "sequence_phylop100way_masked_mlp_shadow_v1",
        "lifecycleState": "shadow",
        "releaseMode": "research_only_conservation_shadow",
        "clinicalUse": False,
        "conservationArtifactRelease": "phyloP-release-123",
        "splitProtocol": "deterministic gene-held-out split",
        "randomSeeds": [1729],
        "artifacts": [{"path": name, "sha256": "a" * 64} for name in required],
    }


def test_shadow_fusion_manifest_requires_non_activatable_shadow_semantics():
    manifest = ShadowFusionManifest.model_validate(valid_manifest())
    manifest.assert_shadow_only()

    activatable = valid_manifest()
    activatable["lifecycleState"] = "research_ready"
    with pytest.raises(ValueError):
        ShadowFusionManifest.model_validate(activatable)

    clinical_use = valid_manifest()
    clinical_use["clinicalUse"] = True
    with pytest.raises(ValueError):
        ShadowFusionManifest.model_validate(clinical_use)


def test_shadow_fusion_manifest_requires_complete_shadow_evidence_set():
    incomplete = valid_manifest()
    incomplete["artifacts"][-1] = {"path": "runtime_metadata.json", "sha256": "a" * 64}
    with pytest.raises(ValueError, match="promotion_gate"):
        ShadowFusionManifest.model_validate(incomplete).assert_shadow_only()
