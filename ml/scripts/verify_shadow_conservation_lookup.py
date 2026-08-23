"""Verify a real local conservation artifact through the shadow-only lookup contract."""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPOSITORY_ROOT / "services" / "inference"))

from conservation import load_shadow_conservation_lookup, shadow_conservation_observation  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("artifact_directory", type=Path)
    args = parser.parse_args()

    os.environ["CONSERVATION_SHADOW_ENABLED"] = "true"
    os.environ["CONSERVATION_SHADOW_RELEASE_MODE"] = "shadow"
    os.environ["CONSERVATION_ARTIFACT_DIRECTORY"] = str(args.artifact_directory)
    load_shadow_conservation_lookup.cache_clear()
    lookup = load_shadow_conservation_lookup()
    chromosome = next(iter(sorted(lookup.positions_by_chromosome)))
    position = int(lookup.positions_by_chromosome[chromosome][0])
    observation = shadow_conservation_observation(
        genome_build=lookup.manifest.genome_build,
        chromosome=chromosome,
        position=position,
    )
    if observation["state"] != "available" or observation["score"] is None:
        raise RuntimeError("The validated local artifact did not return an available shadow observation.")
    print(
        json.dumps(
            {
                "artifactReleaseId": lookup.manifest.release_id,
                "genomeBuild": lookup.manifest.genome_build,
                "chromosome": chromosome,
                "position": position,
                "state": observation["state"],
                "probabilityInput": observation["probabilityInput"],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
