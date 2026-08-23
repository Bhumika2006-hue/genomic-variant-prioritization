"""Strictly validate a completed real Kaggle masked-fusion shadow output."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPOSITORY_ROOT / "ml" / "src"))
from locus_ml.shadow_release import validate_shadow_fusion_output  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output_directory", type=Path)
    args = parser.parse_args()
    manifest = validate_shadow_fusion_output(args.output_directory)
    print(f"Validated non-activatable shadow fusion release {manifest.release_id}")


if __name__ == "__main__":
    main()
