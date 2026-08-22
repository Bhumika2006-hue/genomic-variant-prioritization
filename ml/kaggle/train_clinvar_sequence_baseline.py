"""Kaggle GPU training for a clearly labelled, non-clinical ClinVar sequence-only baseline.

This job deliberately does not create a production multimodal release. It provides a
versioned baseline, a gene-held-out evaluation, and per-epoch private checkpoints.
An `HF_TOKEN` Kaggle Secret with write access is mandatory; no token is stored here.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import requests
import torch
from huggingface_hub import HfApi
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
from torch import nn
from torch.utils.data import DataLoader, TensorDataset

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from locus_ml.release import Metrics, ReleaseManifest

CLINVAR_URL = "https://ftp.ncbi.nlm.nih.gov/pub/clinvar/tab_delimited/variant_summary.txt.gz"
MODEL_REPO = "bhumika-tewari-282006/locus-variant-prioritization-model"
DATASET_REPO = "bhumika-tewari-282006/locus-variant-prioritization-data"
AA3_TO_1 = {"Ala": "A", "Arg": "R", "Asn": "N", "Asp": "D", "Cys": "C", "Gln": "Q", "Glu": "E", "Gly": "G", "His": "H", "Ile": "I", "Leu": "L", "Lys": "K", "Met": "M", "Phe": "F", "Pro": "P", "Ser": "S", "Thr": "T", "Trp": "W", "Tyr": "Y", "Val": "V"}
AA = "ACDEFGHIKLMNPQRSTVWY"
MISSENSE_PATTERN = re.compile(r"p\.([A-Z][a-z]{2})(\d+)([A-Z][a-z]{2})")


def kaggle_secret(name: str) -> str:
    try:
        from kaggle_secrets import UserSecretsClient
        token = UserSecretsClient().get_secret(name)
    except Exception as exc:
        raise RuntimeError(f"Kaggle Secret {name} is required for resumable private artifact uploads.") from exc
    if not token:
        raise RuntimeError(f"Kaggle Secret {name} is empty.")
    return token


def label_significance(value: str) -> int | None:
    normalized = value.lower()
    if "conflict" in normalized or "uncertain" in normalized or "not provided" in normalized:
        return None
    if "pathogenic" in normalized:
        return 1
    if "benign" in normalized:
        return 0
    return None


def parse_missense(name: str) -> tuple[str, int, str] | None:
    match = MISSENSE_PATTERN.search(name)
    if not match:
        return None
    reference, position, alternate = match.groups()
    if reference not in AA3_TO_1 or alternate not in AA3_TO_1:
        return None
    return AA3_TO_1[reference], int(position), AA3_TO_1[alternate]


def deterministic_gene_fold(gene: str) -> int:
    return int(hashlib.sha256(gene.encode()).hexdigest()[:8], 16) % 5


def one_hot_features(frame: pd.DataFrame) -> np.ndarray:
    lookup = {amino_acid: index for index, amino_acid in enumerate(AA)}
    matrix = np.zeros((len(frame), 41), dtype=np.float32)
    rows = np.arange(len(frame))
    matrix[rows, frame["ref"].map(lookup).to_numpy()] = 1.0
    matrix[rows, 20 + frame["alt"].map(lookup).to_numpy()] = 1.0
    matrix[:, 40] = np.minimum(frame["protein_position"].to_numpy(dtype=np.float32), 5000) / 5000
    return matrix


def prepare_dataset(destination: Path) -> pd.DataFrame:
    raw = pd.read_csv(CLINVAR_URL, sep="\t", compression="gzip", low_memory=False)
    required = {"Name", "GeneSymbol", "ClinicalSignificance", "Assembly", "Type", "OriginSimple"}
    missing = required - set(raw.columns)
    if missing:
        raise RuntimeError(f"ClinVar schema changed; missing {sorted(missing)}")
    rows: list[dict] = []
    for record in raw.itertuples(index=False):
        row = record._asdict()
        if row["Assembly"] != "GRCh38" or row["Type"] != "single nucleotide variant" or str(row["OriginSimple"]).lower() != "germline":
            continue
        label = label_significance(str(row["ClinicalSignificance"]))
        parsed = parse_missense(str(row["Name"]))
        gene = str(row["GeneSymbol"]).split(";")[0].strip()
        if label is None or not parsed or not gene or gene == "nan":
            continue
        reference, position, alternate = parsed
        rows.append({"gene": gene, "ref": reference, "alt": alternate, "protein_position": position, "label": label, "source": "ClinVar", "source_url": CLINVAR_URL})
    frame = pd.DataFrame(rows).drop_duplicates(subset=["gene", "ref", "alt", "protein_position", "label"])
    if len(frame) < 1000 or frame["label"].nunique() != 2:
        raise RuntimeError("ClinVar filtering did not yield a viable binary germline missense training set.")
    destination.parent.mkdir(parents=True, exist_ok=True)
    frame.to_parquet(destination, index=False)
    return frame


class SequenceBaseline(nn.Module):
    def __init__(self) -> None:
        super().__init__()
        self.layers = nn.Sequential(nn.Linear(41, 128), nn.GELU(), nn.Dropout(0.15), nn.Linear(128, 1))

    def forward(self, values: torch.Tensor) -> torch.Tensor:
        return self.layers(values).squeeze(-1)


def temperature_scale(logits: np.ndarray, labels: np.ndarray) -> float:
    candidates = np.linspace(0.5, 3.0, 101)
    best = min(candidates, key=lambda temperature: float(nn.functional.binary_cross_entropy_with_logits(torch.tensor(logits / temperature), torch.tensor(labels, dtype=torch.float32))))
    return float(best)


def upload_checkpoint(api: HfApi, release_id: str, path: Path, epoch: int) -> None:
    api.upload_file(path_or_fileobj=str(path), path_in_repo=f"runs/{release_id}/checkpoints/epoch-{epoch:02d}.pt", repo_id=MODEL_REPO, repo_type="model", commit_message=f"Checkpoint {release_id} epoch {epoch}")


def main() -> None:
    torch.manual_seed(1729)
    np.random.seed(1729)
    token = kaggle_secret("HF_TOKEN")
    api = HfApi(token=token)
    api.create_repo(repo_id=MODEL_REPO, repo_type="model", private=True, exist_ok=True)
    api.create_repo(repo_id=DATASET_REPO, repo_type="dataset", private=True, exist_ok=True)
    release_id = datetime.now(timezone.utc).strftime("clinvar-sequence-baseline-%Y%m%d-%H%M%S")
    output = Path("/kaggle/working") / release_id
    dataset_path = output / "clinvar_germline_missense.parquet"
    frame = prepare_dataset(dataset_path)
    frame["fold"] = frame["gene"].map(deterministic_gene_fold)
    train = frame[frame["fold"] <= 2]
    validation = frame[frame["fold"] == 3]
    held_out = frame[frame["fold"] == 4]
    features = one_hot_features(frame)
    train_features, validation_features, held_out_features = features[frame["fold"].to_numpy() <= 2], features[frame["fold"].to_numpy() == 3], features[frame["fold"].to_numpy() == 4]
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model = SequenceBaseline().to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=2e-3, weight_decay=1e-4)
    loader = DataLoader(TensorDataset(torch.tensor(train_features), torch.tensor(train["label"].to_numpy(dtype=np.float32))), batch_size=512, shuffle=True)
    checkpoint_path = output / "checkpoint.pt"
    for epoch in range(1, 11):
        model.train()
        for batch_features, batch_labels in loader:
            optimizer.zero_grad(set_to_none=True)
            loss = nn.functional.binary_cross_entropy_with_logits(model(batch_features.to(device)), batch_labels.to(device))
            loss.backward()
            optimizer.step()
        torch.save({"state_dict": model.state_dict(), "epoch": epoch, "architecture": "sequence_only_mlp_v1"}, checkpoint_path)
        upload_checkpoint(api, release_id, checkpoint_path, epoch)
    model.eval()
    with torch.no_grad():
        validation_logits = model(torch.tensor(validation_features).to(device)).cpu().numpy()
        held_out_logits = model(torch.tensor(held_out_features).to(device)).cpu().numpy()
    temperature = temperature_scale(validation_logits, validation["label"].to_numpy())
    probability = 1 / (1 + np.exp(-(held_out_logits / temperature)))
    metrics = Metrics(auroc=float(roc_auc_score(held_out["label"], probability)), auprc=float(average_precision_score(held_out["label"], probability)), expected_calibration_error=float(np.mean(np.abs(probability - held_out["label"].to_numpy()))), brier_score=float(brier_score_loss(held_out["label"], probability)))
    calibration_path = output / "calibration.json"
    calibration_path.write_text(json.dumps({"method": "temperature_scaling", "temperature": temperature, "validation_fold": 3}, indent=2))
    feature_config_path = output / "feature_config.json"
    feature_config_path.write_text(json.dumps({"feature_set": "amino_acid_substitution_plus_capped_position", "modalities": {"structure": "missing", "conservation": "missing", "phenotype": "missing"}, "inference_path": "sequence_only", "clinical_use": "prohibited"}, indent=2))
    provenance_path = output / "dataset_provenance.json"
    provenance_path.write_text(json.dumps({"source": "ClinVar", "source_url": CLINVAR_URL, "retrieved_at": datetime.now(timezone.utc).isoformat(), "filter": "GRCh38, germline, single nucleotide variant, parseable missense, benign/likely benign vs pathogenic/likely pathogenic"}, indent=2))
    manifest = ReleaseManifest.from_artifacts(release_id=release_id, git_revision=os.environ.get("GITHUB_SHA", "kaggle-submitted-source"), dataset_release=f"{release_id}-dataset", split_protocol="deterministic gene-held-out split: folds 0-2 train, 3 calibration, 4 held out", calibration_method="temperature_scaling", random_seeds=[1729], hyperparameters={"epochs": 10, "learning_rate": 0.002, "architecture": "sequence_only_mlp_v1", "clinical_use": False}, metrics=metrics, artifact_paths=[(str(checkpoint_path), "checkpoint"), (str(calibration_path), "calibration"), (str(feature_config_path), "feature_config")])
    manifest.assert_release_ready()
    manifest_path = output / "manifest.json"
    manifest_path.write_text(manifest.model_dump_json(indent=2))
    api.upload_folder(repo_id=DATASET_REPO, repo_type="dataset", folder_path=str(output), path_in_repo=f"releases/{release_id}", commit_message=f"Publish ClinVar sequence baseline dataset {release_id}", ignore_patterns=["checkpoint.pt"])
    api.upload_folder(repo_id=MODEL_REPO, repo_type="model", folder_path=str(output), path_in_repo=f"releases/{release_id}", commit_message=f"Publish non-clinical sequence baseline {release_id}")
    print(json.dumps({"releaseId": release_id, "datasetRows": len(frame), "heldOutMetrics": metrics.model_dump(), "warning": "Sequence-only baseline only; not a production multimodal or clinical release."}, indent=2))


if __name__ == "__main__":
    main()
