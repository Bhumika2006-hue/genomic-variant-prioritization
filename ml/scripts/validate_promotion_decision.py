"""Validate a human-supplied fusion shadow promotion decision without activating anything."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPOSITORY_ROOT / "ml" / "src"))
from locus_ml.promotion import GovernedPromotionDecision  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("decision_json", type=Path, help="Qualified human review and governance decision record")
    args = parser.parse_args()
    decision = GovernedPromotionDecision.model_validate_json(args.decision_json.read_text(encoding="utf-8"))
    decision.assert_valid_decision()
    print(f"Validated governance decision {decision.decision_reference} for {decision.release_id}; activation remains {decision.activation_performed}.")


if __name__ == "__main__":
    main()
