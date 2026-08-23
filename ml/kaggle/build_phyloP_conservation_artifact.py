"""Build a real, versioned GRCh38 phyloP100way artifact for eligible ClinVar variants.

Run in Kaggle after installing `pyBigWig` and `pyarrow`. The job downloads the
published UCSC phyloP BigWig and NCBI ClinVar summary, writes a provenance-rich
Parquet artifact to Kaggle Outputs, and never generates synthetic conservation scores.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import pyBigWig
import requests


CLINVAR_URL = "https://ftp.ncbi.nlm.nih.gov/pub/clinvar/tab_delimited/variant_summary.txt.gz"
PHYLOP_URL = "https://hgdownload.soe.ucsc.edu/goldenPath/hg38/phyloP100way/hg38.phyloP100way.bw"
REQUIRED_COLUMNS = {"VariationID", "Assembly", "Type", "OriginSimple", "Chromosome", "Start", "GeneSymbol"}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def download(url: str, destination: Path) -> None:
    with requests.get(url, stream=True, timeout=300) as response:
        response.raise_for_status()
        with destination.open("wb") as handle:
            for chunk in response.iter_content(chunk_size=1024 * 1024):
                if chunk:
                    handle.write(chunk)


def normalized_chromosome(value: object) -> str | None:
    chromosome = str(value).replace("chr", "").upper()
    return chromosome if chromosome in {str(item) for item in range(1, 23)} | {"X", "Y", "MT"} else None


def bigwig_chromosome(chromosome: str, available: dict[str, int]) -> str | None:
    candidates = (f"chr{chromosome}", "chrM" if chromosome == "MT" else "")
    return next((candidate for candidate in candidates if candidate and candidate in available), None)


def main() -> None:
    release_id = datetime.now(timezone.utc).strftime("clinvar-grch38-phylop100way-%Y%m%d-%H%M%S")
    output = Path("/kaggle/working/locus-conservation-outputs") / release_id
    output.mkdir(parents=True, exist_ok=True)
    bigwig_path = output / "hg38.phyloP100way.bw"
    download(PHYLOP_URL, bigwig_path)
    raw = pd.read_csv(CLINVAR_URL, sep="\t", compression="gzip", low_memory=False)
    missing = REQUIRED_COLUMNS - set(raw.columns)
    if missing:
        raise RuntimeError(f"ClinVar schema changed; missing {sorted(missing)}")
    eligible = raw[(raw["Assembly"] == "GRCh38") & (raw["Type"] == "single nucleotide variant") & (raw["OriginSimple"].astype(str).str.lower() == "germline")].copy()
    eligible["chromosome"] = eligible["Chromosome"].map(normalized_chromosome)
    eligible["position"] = pd.to_numeric(eligible["Start"], errors="coerce").astype("Int64")
    eligible = eligible.dropna(subset=["chromosome", "position"])
    with pyBigWig.open(str(bigwig_path)) as reader:
        available_chromosomes = reader.chroms()

        def lookup(row: pd.Series) -> float:
            chromosome = bigwig_chromosome(str(row["chromosome"]), available_chromosomes)
            position = int(row["position"])
            if chromosome is None or position < 1 or position > available_chromosomes[chromosome]:
                return np.nan
            value = reader.values(chromosome, position - 1, position)[0]
            return float(value) if value is not None and not np.isnan(value) else np.nan
        eligible["phyloP100way"] = eligible.apply(lookup, axis=1)
    artifact = eligible[["VariationID", "GeneSymbol", "chromosome", "position", "phyloP100way"]].rename(columns={"VariationID": "clinvarVariationId", "GeneSymbol": "gene"}).drop_duplicates()
    artifact_path = output / "clinvar_grch38_phyloP100way.parquet"
    artifact.to_parquet(artifact_path, index=False)
    manifest = {
        "schemaVersion": "1.0",
        "releaseId": release_id,
        "genomeBuild": "GRCh38",
        "scoreName": "phyloP100way",
        "sourceUrl": PHYLOP_URL,
        "sourceChecksumSha256": sha256(bigwig_path),
        "artifactChecksumSha256": sha256(artifact_path),
        "coordinateSystem": "GRCh38_1_based",
        "totalCandidateVariants": int(len(artifact)),
        "scoredVariants": int(artifact["phyloP100way"].notna().sum()),
    }
    (output / "conservation_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    scoreable_coordinates = artifact.apply(
        lambda row: (
            (chromosome := bigwig_chromosome(str(row["chromosome"]), available_chromosomes)) is not None
            and 1 <= int(row["position"]) <= available_chromosomes[chromosome]
        ),
        axis=1,
    )
    report = {
        "clinvarSourceUrl": CLINVAR_URL,
        "createdAt": datetime.now(timezone.utc).isoformat(),
        "bigWigContigs": len(available_chromosomes),
        "coordinatesOutsideBigWigBounds": int((~scoreable_coordinates).sum()),
        "warning": "Research feature artifact only; requires separate fusion-model training, evaluation, calibration, and approval before activation.",
    }
    (output / "conservation_build_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({"releaseId": release_id, "outputDirectory": str(output), "coverage": manifest["scoredVariants"] / max(manifest["totalCandidateVariants"], 1)}, indent=2))


if __name__ == "__main__":
    main()
