# Kaggle Training Workflow

This private GPU kernel downloads the current public ClinVar tab-delimited release, filters only parseable GRCh38 germline missense records with binary benign/pathogenic labels, and evaluates a **sequence-only baseline** with a deterministic gene-held-out split. It is explicitly excluded from production clinical inference.

Before pushing the kernel, create a Kaggle Secret named `HF_TOKEN` with a fine-grained Hugging Face token that can write only to the private `locus-variant-prioritization-model` and `locus-variant-prioritization-data` repositories. The job refuses to train without that secret and publishes an encrypted private checkpoint after each epoch.
