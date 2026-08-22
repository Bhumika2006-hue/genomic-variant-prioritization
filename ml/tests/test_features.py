import pytest
from locus_ml.features import FeatureAvailability, ModalityState, normalized_hpo_terms, validate_missense_variant


def test_sequence_fallback_is_explicit_when_all_nonsequence_modalities_are_missing():
    availability = FeatureAvailability(ModalityState.MISSING, ModalityState.MISSING, ModalityState.MISSING)
    assert availability.inference_path == "sequence_only"
    assert availability.missing_modalities == ["structure", "conservation", "phenotype"]


def test_hpo_terms_are_normalized_and_deduplicated():
    assert normalized_hpo_terms([" hp:0001250 ", "HP:0001250", "HP:0004322"]) == ("HP:0001250", "HP:0004322")


@pytest.mark.parametrize("reference,alternate,position", [("A", "A", 1), ("X", "A", 1), ("A", "X", 1), ("A", "C", 0)])
def test_only_genuine_canonical_missense_variants_are_valid(reference: str, alternate: str, position: int):
    with pytest.raises(ValueError):
        validate_missense_variant(reference, alternate, position)

