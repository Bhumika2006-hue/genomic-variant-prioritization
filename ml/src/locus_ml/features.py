from dataclasses import dataclass
from enum import Enum
from typing import Iterable


class ModalityState(str, Enum):
    AVAILABLE = "available"
    MISSING = "missing"
    LOW_CONFIDENCE = "low_confidence"


@dataclass(frozen=True)
class FeatureAvailability:
    structure: ModalityState
    conservation: ModalityState
    phenotype: ModalityState

    @property
    def inference_path(self) -> str:
        if all(value is ModalityState.MISSING for value in (self.structure, self.conservation, self.phenotype)):
            return "sequence_only"
        return "multimodal"

    @property
    def missing_modalities(self) -> list[str]:
        return [name for name, state in (("structure", self.structure), ("conservation", self.conservation), ("phenotype", self.phenotype)) if state is not ModalityState.AVAILABLE]


CANONICAL_AA = frozenset("ACDEFGHIKLMNPQRSTVWY")


def validate_missense_variant(reference: str, alternate: str, position: int) -> None:
    if reference not in CANONICAL_AA or alternate not in CANONICAL_AA:
        raise ValueError("Only canonical one-letter amino-acid substitutions are accepted.")
    if reference == alternate:
        raise ValueError("Reference and alternate amino acids must differ for a missense variant.")
    if position < 1:
        raise ValueError("Protein position must be a positive integer.")


def normalized_hpo_terms(terms: Iterable[str]) -> tuple[str, ...]:
    normalized = tuple(sorted({term.strip().upper() for term in terms if term.strip()}))
    invalid = [term for term in normalized if not (term.startswith("HP:") and len(term) == 10 and term[3:].isdigit())]
    if invalid:
        raise ValueError(f"Invalid HPO identifier(s): {', '.join(invalid[:3])}")
    return normalized

