from conservation import conservation_abstention, load_shadow_conservation_lookup, shadow_conservation_observation, validate_conservation_manifest


def valid_manifest() -> dict:
    return {
        "schemaVersion": "1.0",
        "releaseId": "phyloP-test-release",
        "genomeBuild": "GRCh38",
        "scoreName": "phyloP100way",
        "sourceUrl": "https://example.invalid/phyloP.bw",
        "sourceChecksumSha256": "a" * 64,
        "artifactChecksumSha256": "b" * 64,
        "coordinateSystem": "GRCh38_1_based",
        "totalCandidateVariants": 10,
        "scoredVariants": 8,
    }


def test_conservation_manifest_requires_valid_coverage_and_checksums():
    manifest = validate_conservation_manifest(valid_manifest())
    assert manifest.score_name == "phyloP100way"
    invalid = valid_manifest()
    invalid["scoredVariants"] = 11
    try:
        validate_conservation_manifest(invalid)
    except ValueError as error:
        assert "cannot exceed" in str(error)
    else:
        raise AssertionError("Invalid conservation coverage was accepted.")


def test_conservation_abstention_is_explicit_for_unreleased_missing_and_mismatched_data():
    assert conservation_abstention(genome_build="GRCh38", chromosome=None, position=None, artifact=None)["state"] == "missing_coordinates"
    assert conservation_abstention(genome_build="GRCh38", chromosome="17", position=43044295, artifact=None)["state"] == "unreleased"
    artifact = validate_conservation_manifest(valid_manifest())
    assert conservation_abstention(genome_build="GRCh37", chromosome="17", position=43044295, artifact=artifact)["state"] == "build_mismatch"
    assert conservation_abstention(genome_build="GRCh38", chromosome="17", position=43044295, artifact=artifact)["state"] == "available_for_lookup"


def test_active_baseline_keeps_shadow_lookup_disabled(monkeypatch):
    monkeypatch.delenv("CONSERVATION_SHADOW_ENABLED", raising=False)
    monkeypatch.delenv("CONSERVATION_ARTIFACT_DIRECTORY", raising=False)
    load_shadow_conservation_lookup.cache_clear()
    observation = shadow_conservation_observation(genome_build="GRCh38", chromosome="17", position=43044295)
    assert observation["state"] == "disabled"
    assert observation["score"] is None
    assert observation["probabilityInput"] == "none"
