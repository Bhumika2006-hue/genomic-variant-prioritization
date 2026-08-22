from datetime import datetime
from enum import Enum
from typing import Annotated, Literal
from pydantic import BaseModel, ConfigDict, Field, field_validator


def to_camel(value: str) -> str:
    head, *tail = value.split("_")
    return head + "".join(part.title() for part in tail)


class CamelModel(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True, alias_generator=to_camel)


ProteinResidue = Annotated[str, Field(pattern=r"^[ACDEFGHIKLMNPQRSTVWY]$")]
HpoTerm = Annotated[str, Field(pattern=r"^HP:[0-9]{7}$")]


class Role(str, Enum):
    OWNER = "owner"
    ADMIN = "admin"
    ANALYST = "analyst"
    REVIEWER = "reviewer"


class VariantInput(CamelModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, populate_by_name=True, alias_generator=to_camel)
    gene: Annotated[str, Field(pattern=r"^[A-Z0-9-]{1,32}$")]
    transcript: Annotated[str, Field(min_length=3, max_length=64)]
    protein_position: Annotated[int, Field(ge=1)]
    reference_amino_acid: ProteinResidue
    alternate_amino_acid: ProteinResidue
    genome_build: Literal["GRCh37", "GRCh38"] | None = None
    chromosome: Annotated[str, Field(max_length=8)] | None = None
    position: Annotated[int, Field(ge=1)] | None = None
    reference_allele: Annotated[str, Field(max_length=100)] | None = None
    alternate_allele: Annotated[str, Field(max_length=100)] | None = None

    @field_validator("alternate_amino_acid")
    @classmethod
    def must_change_residue(cls, alternate: str, info):
        reference = info.data.get("reference_amino_acid")
        if reference and alternate == reference:
            raise ValueError("alternate amino acid must differ from reference amino acid")
        return alternate

    @property
    def variant_key(self) -> str:
        return f"{self.gene}:{self.transcript}:p.{self.reference_amino_acid}{self.protein_position}{self.alternate_amino_acid}"


class CreateWorkspaceRequest(CamelModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, populate_by_name=True, alias_generator=to_camel)
    name: Annotated[str, Field(min_length=2, max_length=100)]


class CreateCaseRequest(CamelModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, populate_by_name=True, alias_generator=to_camel)
    name: Annotated[str, Field(min_length=2, max_length=160)]
    description: Annotated[str, Field(max_length=2000)] | None = None
    retention_days: Annotated[int, Field(ge=1, le=3650)] = 365


class CreateAnalysisRequest(CamelModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True, alias_generator=to_camel)
    contract_version: Literal["1.0"] = "1.0"
    workspace_id: Annotated[str, Field(min_length=1, max_length=128)]
    case_id: Annotated[str, Field(min_length=1, max_length=128)]
    idempotency_key: Annotated[str, Field(min_length=16, max_length=128)]
    variants: Annotated[list[VariantInput], Field(min_length=1, max_length=500)]
    hpo_terms: Annotated[list[HpoTerm], Field(max_length=250)] = []

    @field_validator("hpo_terms")
    @classmethod
    def unique_hpo_terms(cls, terms: list[str]) -> list[str]:
        if len(set(terms)) != len(terms):
            raise ValueError("HPO terms must be unique")
        return terms


class AnalysisStatus(str, Enum):
    QUEUED = "queued"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"


class SafetyNotice(CamelModel):
    expert_review_required: Literal[True] = True
    message: str = "Decision support only. A qualified genetics professional must review all results with laboratory and clinical evidence."


class AnalysisResponse(CamelModel):
    analysis_id: str
    status: AnalysisStatus
    created_at: datetime
    safety: SafetyNotice = SafetyNotice()
    model_release: str | None = None
    dataset_release: str | None = None
    result: dict | None = None
    error_code: str | None = None


class AuditEvent(CamelModel):
    action: str
    actor_uid: str
    workspace_id: str
    resource_type: str
    resource_id: str
    created_at: datetime
    metadata: dict[str, str | int | float | bool | None] = {}
