# Kaggle Training Workflow

This private GPU kernel downloads the current public ClinVar tab-delimited release, filters only parseable GRCh38 germline missense records with binary benign/pathogenic labels, and evaluates a **sequence-only baseline** with a deterministic gene-held-out split. It is explicitly excluded from production clinical inference.

Every checkpoint, the processed data file, provenance, calibration, metrics, feature configuration, and validated release manifest are written under `/kaggle/working/locus-outputs/<release-id>/`. Kaggle retains that directory as Kernel Output. Download the completed output archive after the run, then publish it from the secure local environment with `ml/scripts/publish_kaggle_output.py`; the training kernel never receives a Hugging Face token.
