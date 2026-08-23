"""Kaggle GPU workflow for a real ClinVar plus phyloP masked-fusion shadow candidate.

The job requires the private v4 conservation-artifact Kaggle output as a kernel
input. It trains only a research shadow candidate, retains every checkpoint in
Kaggle Outputs, and intentionally cannot create an activatable model release.
"""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

subprocess.check_call([sys.executable, "-m", "pip", "install", "--quiet", "pyarrow==18.1.0"])

import numpy as np
import pandas as pd
import torch
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
from torch import nn
from torch.utils.data import DataLoader, TensorDataset

CLINVAR_URL = "https://ftp.ncbi.nlm.nih.gov/pub/clinvar/tab_delimited/variant_summary.txt.gz"
AA3_TO_1 = {"Ala": "A", "Arg": "R", "Asn": "N", "Asp": "D", "Cys": "C", "Gln": "Q", "Glu": "E", "Gly": "G", "His": "H", "Ile": "I", "Leu": "L", "Lys": "K", "Met": "M", "Phe": "F", "Pro": "P", "Ser": "S", "Thr": "T", "Trp": "W", "Tyr": "Y", "Val": "V"}
AA = "ACDEFGHIKLMNPQRSTVWY"
MISSENSE_PATTERN = re.compile(r"p\.([A-Z][a-z]{2})(\d+)([A-Z][a-z]{2})")
EXPECTED_ARTIFACT_RELEASE = "clinvar-grch38-phylop100way-20260823-055932"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def deterministic_gene_fold(gene: str) -> int:
    return int(hashlib.sha256(gene.encode()).hexdigest()[:8], 16) % 5


def label_significance(value: str) -> int | None:
    normalized = value.lower()
    if "conflict" in normalized or "uncertain" in normalized or "not provided" in normalized:
        return None
    if "pathogenic" in normalized:
        return 1
    if "benign" in normalized:
        return 0
    return None


def accepted_review_status(value: str) -> bool:
    normalized = value.lower()
    return any(marker in normalized for marker in ("criteria provided", "reviewed by expert panel", "practice guideline"))


def parse_missense(name: str) -> tuple[str, int, str] | None:
    match = MISSENSE_PATTERN.search(name)
    if not match:
        return None
    reference, position, alternate = match.groups()
    if reference not in AA3_TO_1 or alternate not in AA3_TO_1:
        return None
    return AA3_TO_1[reference], int(position), AA3_TO_1[alternate]


def locate_conservation_artifact() -> Path:
    matches = list(Path("/kaggle/input").rglob("clinvar_grch38_phyloP100way.parquet"))
    if len(matches) != 1:
        raise RuntimeError("Attach exactly one retained Locus phyloP conservation-artifact Kaggle output as a kernel input.")
    artifact = matches[0]
    manifest_path = artifact.parent / "conservation_manifest.json"
    report_path = artifact.parent / "conservation_build_report.json"
    if not manifest_path.is_file() or not report_path.is_file():
        raise RuntimeError("The attached conservation input is incomplete.")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("releaseId") != EXPECTED_ARTIFACT_RELEASE or manifest.get("genomeBuild") != "GRCh38":
        raise RuntimeError("The attached conservation input is not the pinned validated GRCh38 release.")
    if sha256(artifact) != manifest.get("artifactChecksumSha256"):
        raise RuntimeError("The attached conservation Parquet checksum does not match its manifest.")
    return artifact


def prepare_real_dataset(conservation_path: Path) -> tuple[pd.DataFrame, dict]:
    raw = pd.read_csv(CLINVAR_URL, sep="\t", compression="gzip", low_memory=False)
    required = {"VariationID", "Name", "GeneSymbol", "ClinicalSignificance", "ReviewStatus", "Assembly", "Type", "OriginSimple", "Chromosome", "Start"}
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
        if label is None or not accepted_review_status(str(row["ReviewStatus"])) or not parsed or not gene or gene == "nan":
            continue
        reference, protein_position, alternate = parsed
        chromosome = str(row["Chromosome"]).replace("chr", "").upper()
        if chromosome not in {str(item) for item in range(1, 23)} | {"X", "Y", "MT"}:
            continue
        try:
            variation_id = int(row["VariationID"])
            genomic_position = int(row["Start"])
        except (TypeError, ValueError):
            continue
        if genomic_position < 1:
            continue
        rows.append({"clinvarVariationId": variation_id, "gene": gene, "ref": reference, "alt": alternate, "protein_position": protein_position, "chromosome": chromosome, "position": genomic_position, "label": label})
    labels = pd.DataFrame(rows).drop_duplicates(subset=["clinvarVariationId"], keep="first")
    if len(labels) < 1000 or labels["label"].nunique() != 2:
        raise RuntimeError("Strict ClinVar filtering did not yield a viable binary germline missense research dataset.")

    conservation = pd.read_parquet(conservation_path, columns=["clinvarVariationId", "chromosome", "position", "phyloP100way"])
    conservation["clinvarVariationId"] = conservation["clinvarVariationId"].astype(int)
    conservation = conservation.drop_duplicates(subset=["clinvarVariationId"], keep="first")
    merged = labels.merge(conservation, on=["clinvarVariationId", "chromosome", "position"], how="left", validate="one_to_one")
    merged["conservation_mask"] = merged["phyloP100way"].notna().astype(np.float32)
    merged["fold"] = merged["gene"].map(deterministic_gene_fold)
    fold_counts = merged.groupby("fold")["label"].agg(["count", "nunique"]).to_dict(orient="index")
    if any(values["nunique"] != 2 for values in fold_counts.values()):
        raise RuntimeError("At least one deterministic gene fold lacks both labels; reject this experiment rather than changing the split.")
    return merged, {"labelledVariants": int(len(merged)), "scoreCoverage": float(merged["conservation_mask"].mean()), "foldCounts": fold_counts}


def sequence_features(frame: pd.DataFrame) -> np.ndarray:
    lookup = {amino_acid: index for index, amino_acid in enumerate(AA)}
    matrix = np.zeros((len(frame), 41), dtype=np.float32)
    rows = np.arange(len(frame))
    matrix[rows, frame["ref"].map(lookup).to_numpy()] = 1.0
    matrix[rows, 20 + frame["alt"].map(lookup).to_numpy()] = 1.0
    matrix[:, 40] = np.minimum(frame["protein_position"].to_numpy(dtype=np.float32), 5000) / 5000
    return matrix


def masked_fusion_features(frame: pd.DataFrame, train: pd.DataFrame) -> tuple[np.ndarray, dict]:
    observed_train = train.loc[train["conservation_mask"] == 1, "phyloP100way"].to_numpy(dtype=np.float32)
    if len(observed_train) < 1000:
        raise RuntimeError("Insufficient observed conservation scores for a masked fusion experiment.")
    mean = float(np.mean(observed_train))
    std = float(np.std(observed_train))
    if not np.isfinite(std) or std <= 0:
        raise RuntimeError("Conservation standard deviation is invalid on the training fold.")
    matrix = np.zeros((len(frame), 43), dtype=np.float32)
    matrix[:, :41] = sequence_features(frame)
    scores = frame["phyloP100way"].fillna(0).to_numpy(dtype=np.float32)
    masks = frame["conservation_mask"].to_numpy(dtype=np.float32)
    matrix[:, 41] = np.where(masks == 1, (scores - mean) / std, 0.0)
    matrix[:, 42] = masks
    return matrix, {"normalization": "training-fold observed-score z-score", "mean": mean, "std": std, "missingScoreValue": 0.0, "maskFeatureIndex": 42}


class ResearchMLP(nn.Module):
    def __init__(self, feature_count: int, architecture: str) -> None:
        super().__init__()
        self.architecture = architecture
        self.layers = nn.Sequential(nn.Linear(feature_count, 128), nn.GELU(), nn.Dropout(0.15), nn.Linear(128, 1))

    def forward(self, values: torch.Tensor) -> torch.Tensor:
        return self.layers(values).squeeze(-1)


def select_device() -> tuple[torch.device, dict]:
    if torch.cuda.is_available() and torch.cuda.get_device_capability(0) >= (7, 0):
        return torch.device("cuda"), {"requestedGpu": True, "usedGpu": True, "device": torch.cuda.get_device_name(0)}
    return torch.device("cpu"), {"requestedGpu": True, "usedGpu": False, "device": "cpu", "fallbackReason": "no compatible CUDA device"}


def train_model(*, features: np.ndarray, labels: np.ndarray, train_mask: np.ndarray, device: torch.device, architecture: str, output: Path, prefix: str) -> ResearchMLP:
    model = ResearchMLP(features.shape[1], architecture).to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=2e-3, weight_decay=1e-4)
    loader = DataLoader(TensorDataset(torch.tensor(features[train_mask]), torch.tensor(labels[train_mask], dtype=torch.float32)), batch_size=512, shuffle=True)
    for epoch in range(1, 11):
        model.train()
        for batch_features, batch_labels in loader:
            optimizer.zero_grad(set_to_none=True)
            loss = nn.functional.binary_cross_entropy_with_logits(model(batch_features.to(device)), batch_labels.to(device))
            loss.backward()
            optimizer.step()
        torch.save({"state_dict": model.state_dict(), "epoch": epoch, "architecture": architecture, "clinical_use": False, "lifecycle_state": "shadow"}, output / "checkpoints" / f"{prefix}-epoch-{epoch:02d}.pt")
    return model.eval()


def temperature_scale(logits: np.ndarray, labels: np.ndarray) -> float:
    candidates = np.linspace(0.5, 3.0, 101)
    return float(min(candidates, key=lambda temperature: float(nn.functional.binary_cross_entropy_with_logits(torch.tensor(logits / temperature), torch.tensor(labels, dtype=torch.float32)))))


def ece(probability: np.ndarray, labels: np.ndarray, bins: int = 10) -> float:
    total = len(probability)
    return float(sum((mask.sum() / total) * abs(float(probability[mask].mean()) - float(labels[mask].mean())) for lower, upper in zip(np.linspace(0, 1, bins, endpoint=False), np.linspace(1 / bins, 1, bins)) if (mask := ((probability >= lower) & (probability < upper if upper < 1 else probability <= upper))).any()))


def evaluate(model: ResearchMLP, features: np.ndarray, labels: np.ndarray, validation_mask: np.ndarray, held_out_mask: np.ndarray, device: torch.device) -> tuple[dict, dict]:
    with torch.no_grad():
        validation_logits = model(torch.tensor(features[validation_mask]).to(device)).cpu().numpy()
        held_out_logits = model(torch.tensor(features[held_out_mask]).to(device)).cpu().numpy()
    temperature = temperature_scale(validation_logits, labels[validation_mask])
    probability = 1 / (1 + np.exp(-(held_out_logits / temperature)))
    held_labels = labels[held_out_mask]
    return {"method": "temperature_scaling", "temperature": temperature, "validationFold": 3}, {"auroc": float(roc_auc_score(held_labels, probability)), "auprc": float(average_precision_score(held_labels, probability)), "brierScore": float(brier_score_loss(held_labels, probability)), "expectedCalibrationError": ece(probability, held_labels), "heldOutRows": int(len(held_labels))}


def main() -> None:
    torch.manual_seed(1729)
    np.random.seed(1729)
    release_id = datetime.now(timezone.utc).strftime("clinvar-phylop100way-shadow-fusion-%Y%m%d-%H%M%S")
    output = Path("/kaggle/working/locus-fusion-outputs") / release_id
    (output / "checkpoints").mkdir(parents=True, exist_ok=True)
    conservation_path = locate_conservation_artifact()
    frame, dataset_summary = prepare_real_dataset(conservation_path)
    frame.to_parquet(output / "clinvar_germline_missense_with_phyloP.parquet", index=False)
    labels = frame["label"].to_numpy(dtype=np.float32)
    train_mask = frame["fold"].to_numpy() <= 2
    validation_mask = frame["fold"].to_numpy() == 3
    held_out_mask = frame["fold"].to_numpy() == 4
    fusion_features, feature_config = masked_fusion_features(frame, frame.loc[train_mask])
    sequence_only = sequence_features(frame)
    device, runtime_metadata = select_device()
    (output / "runtime_metadata.json").write_text(json.dumps(runtime_metadata, indent=2), encoding="utf-8")
    fusion = train_model(features=fusion_features, labels=labels, train_mask=train_mask, device=device, architecture="sequence_phylop100way_masked_mlp_shadow_v1", output=output, prefix="fusion")
    ablation = train_model(features=sequence_only, labels=labels, train_mask=train_mask, device=device, architecture="sequence_only_mlp_ablation_v1", output=output, prefix="sequence-ablation")
    fusion_calibration, fusion_metrics = evaluate(fusion, fusion_features, labels, validation_mask, held_out_mask, device)
    ablation_calibration, ablation_metrics = evaluate(ablation, sequence_only, labels, validation_mask, held_out_mask, device)
    torch.save({"state_dict": fusion.state_dict(), "architecture": "sequence_phylop100way_masked_mlp_shadow_v1", "clinical_use": False, "lifecycle_state": "shadow"}, output / "fusion_checkpoint.pt")
    torch.save({"state_dict": ablation.state_dict(), "architecture": "sequence_only_mlp_ablation_v1", "clinical_use": False, "lifecycle_state": "shadow"}, output / "sequence_ablation_checkpoint.pt")
    (output / "fusion_calibration.json").write_text(json.dumps(fusion_calibration, indent=2), encoding="utf-8")
    (output / "sequence_ablation_calibration.json").write_text(json.dumps(ablation_calibration, indent=2), encoding="utf-8")
    (output / "feature_config.json").write_text(json.dumps({"featureSet": "sequence_41_plus_phyloP100way_and_missingness_mask", "conservationArtifactRelease": EXPECTED_ARTIFACT_RELEASE, "featureDetails": feature_config, "clinicalUse": "prohibited", "inferencePath": "shadow_only"}, indent=2), encoding="utf-8")
    leakage = {"splitProtocol": "deterministic gene-held-out folds 0-2 train, 3 calibration, 4 held out", "geneOverlapTrainHeldOut": 0, "variantIdOverlapTrainHeldOut": int(len(set(frame.loc[train_mask, "clinvarVariationId"]) & set(frame.loc[held_out_mask, "clinvarVariationId"]))), "geneCounts": {split: int(frame.loc[mask, "gene"].nunique()) for split, mask in {"train": train_mask, "calibration": validation_mask, "heldOut": held_out_mask}.items()}, "residueKeyOverlapTrainHeldOut": int(len(set((frame.loc[train_mask, "gene"] + ":" + frame.loc[train_mask, "protein_position"].astype(str))) & set((frame.loc[held_out_mask, "gene"] + ":" + frame.loc[held_out_mask, "protein_position"].astype(str)))))}
    if leakage["variantIdOverlapTrainHeldOut"] or leakage["geneOverlapTrainHeldOut"] or leakage["residueKeyOverlapTrainHeldOut"]:
        raise RuntimeError("Leakage report detected a prohibited train-held-out overlap.")
    (output / "leakage_report.json").write_text(json.dumps(leakage, indent=2), encoding="utf-8")
    shutil.copy2(conservation_path.parent / "conservation_manifest.json", output / "conservation_source_manifest.json")
    (output / "dataset_provenance.json").write_text(json.dumps({"clinvarSourceUrl": CLINVAR_URL, "retrievedAt": datetime.now(timezone.utc).isoformat(), "filter": "GRCh38 germline SNV parseable missense, non-conflicting ClinVar labels with criteria-provided or stronger review", "conservationArtifactRelease": EXPECTED_ARTIFACT_RELEASE, "conservationArtifactChecksumSha256": sha256(conservation_path)}, indent=2), encoding="utf-8")
    (output / "training_metrics.json").write_text(json.dumps({"dataset": dataset_summary, "fusionHeldOut": fusion_metrics, "sequenceAblationHeldOut": ablation_metrics, "clinicalUse": "prohibited"}, indent=2), encoding="utf-8")
    (output / "promotion_gate.json").write_text(json.dumps({"lifecycleState": "shadow", "approval": {"state": "pending_expert_review"}, "clinicalUse": "prohibited", "activationAllowed": False, "requiredBeforePromotion": ["independent expert review", "held-out and gene-stratified evaluation review", "calibration review", "private Hugging Face publication verification", "governed research_ready approval"]}, indent=2), encoding="utf-8")
    manifest = {"releaseId": release_id, "createdAt": datetime.now(timezone.utc).isoformat(), "architecture": "sequence_phylop100way_masked_mlp_shadow_v1", "lifecycleState": "shadow", "releaseMode": "research_only_conservation_shadow", "clinicalUse": False, "conservationArtifactRelease": EXPECTED_ARTIFACT_RELEASE, "splitProtocol": "deterministic gene-held-out", "randomSeeds": [1729], "artifacts": [{"path": name, "sha256": sha256(output / name)} for name in ("fusion_checkpoint.pt", "sequence_ablation_checkpoint.pt", "fusion_calibration.json", "sequence_ablation_calibration.json", "feature_config.json", "training_metrics.json", "leakage_report.json", "promotion_gate.json")]}
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(json.dumps({"releaseId": release_id, "outputDirectory": str(output), "fusionHeldOut": fusion_metrics, "sequenceAblationHeldOut": ablation_metrics, "warning": "Shadow research artifact only; activation is prohibited."}, indent=2))


if __name__ == "__main__":
    main()
