# Reproducible ML Workflows

The `ml` package owns deterministic ingestion, normalization, feature construction, model training, calibration, evaluation, ablations, and artifact release. It contains no clinical data, checkpoints, datasets, or tokens. Dataset and model releases are published to private Hugging Face repositories only after a manifest is complete and validated.

Training must run with a gene- or family-held-out split and a separate calibration set. A release must include exact source manifests, code revision, feature configuration, split definition, hyperparameters, random seeds, metrics, calibration assets, and checksums. Kaggle jobs are resumable only from checkpoints already published to the configured private Hugging Face artifact repository.

## Kaggle execution

Configure `HF_TOKEN`, `HF_DATASET_REPO_ID`, and `HF_MODEL_REPO_ID` as Kaggle secrets. The Kaggle API credential is not placed in this repository; when job submission is necessary, use the Kaggle secret store or a local ignored credential file. Invoke the command-line entry points with approved source snapshots and never permit a release command to select unpinned `latest` artifacts.

