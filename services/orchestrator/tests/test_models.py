import pytest
from app.models import CreateAnalysisRequest, VariantInput


def valid_variant() -> dict:
    return {"gene": "SCN1A", "transcript": "NM_001165963.4", "proteinPosition": 123, "referenceAminoAcid": "A", "alternateAminoAcid": "V", "genomeBuild": "GRCh38"}


def test_analysis_contract_accepts_camel_case_payloads_and_normalizes_to_server_fields():
    request = CreateAnalysisRequest(workspaceId="workspace-1", caseId="case-1", idempotencyKey="idempotency-key-012345", variants=[valid_variant()], hpoTerms=["HP:0001250"])
    assert request.workspace_id == "workspace-1"
    assert request.variants[0].variant_key == "SCN1A:NM_001165963.4:p.A123V"
    assert request.model_dump(by_alias=True)["workspaceId"] == "workspace-1"


def test_analysis_contract_rejects_duplicate_hpo_terms():
    with pytest.raises(ValueError, match="unique"):
        CreateAnalysisRequest(workspaceId="workspace-1", caseId="case-1", idempotencyKey="idempotency-key-012345", variants=[valid_variant()], hpoTerms=["HP:0001250", "HP:0001250"])


def test_variant_contract_rejects_a_nonmissense_substitution():
    data = valid_variant()
    data["alternateAminoAcid"] = "A"
    with pytest.raises(ValueError, match="differ"):
        VariantInput.model_validate(data)

