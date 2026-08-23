# Conservation Fusion Research Training Specification

## Purpose and boundary

This specification defines a reproducible **research-only** masked conservation-fusion experiment. It does not authorize a production model update. The current release remains `research_only_sequence_baseline`; any trained fusion output may enter only a `shadow` candidate state until an independent expert review and governed promotion decision are recorded.

ClinVar asks downstream users not to use its information for direct medical decision-making without genetics-professional review.[1] ClinGen guidance frames calibrated computational predictors as contributory evidence rather than a standalone classification source.[2] These constraints remain binding regardless of held-out metrics.

## Real inputs, labels, and filtering

| Dataset role | Real source | Required filtering | Prohibited shortcut |
|---|---|---|---|
| Labels and sequence fields | Pinned Kaggle download of NCBI ClinVar `variant_summary.txt.gz` | GRCh38, germline, single-nucleotide, parseable missense, non-conflicting `Benign`/`Likely benign` or `Pathogenic`/`Likely pathogenic` labels | No VUS, conflicting, or fabricated labels |
| Conservation feature | The checksum-validated private `clinvar-grch38-phylop100way-20260823-055932` artifact | Exact join on ClinVar VariationID, chromosome, and 1-based genomic position | No live UCSC query, imputation, fabricated score, or coordinate lift-over |
| Evaluation | Deterministic held-out gene fold plus time-aware review | Variant, residue-position, gene, and training-source overlap reports | No random-only split or aggregate-only performance claim |

The fusion feature vector is the existing 41 sequence features plus a numeric phyloP100way score and a binary observed-score mask. The numeric score is set to zero **only when the mask is zero**, which prevents an absent value from being interpreted as a real phyloP score. No synthetic conservation values or imputed observations are permitted. The experiment will report actual missingness and will be rejected if the training data cannot support a missingness analysis.

## Leakage-resistant split and evaluation

The immutable five-fold assignment hashes a gene identifier. Folds 0–2 form training, fold 3 fits the calibration layer, and fold 4 remains untouched until model selection completes. The workflow also records overlap of variant IDs and amino-acid residue positions across splits. Gene-aware or domain-aware reporting is required because performance and label availability vary across genes, and pooled ClinVar metrics can conceal those differences.[3]

| Evidence | Minimum retained artifact |
|---|---|
| Training provenance | Source URLs, retrieval time, source/artifact SHA-256 values, source row counts, filters, random seed, source-artifact release ID |
| Checkpoints | Every epoch checkpoint retained in Kaggle Outputs |
| Selection | Validation-only model selection record; no held-out threshold tuning |
| Calibration | Temperature parameter fitted on fold 3, reliability table, Brier score, ECE definition, and validation-set identifiers |
| Held-out report | AUROC, AUPRC, Brier score, ECE, score coverage/missingness, baseline-vs-fusion comparison, and gene-stratified counts |
| Failure evidence | Explicit check failure if a label, artifact checksum, coverage count, split, or required report is absent |

The design intentionally treats held-out performance as research evidence, not clinical evidence. Training and evaluation must account for variant-level and gene-level circularity; otherwise performance can be overstated.[3] Clinical-label and feature provenance must also be retained to prevent double counting when a reviewer combines independent evidence.[3]

## Release and promotion gate

The local publisher may upload a complete output only to a **private** Hugging Face model/dataset repository. It must generate `lifecycleState: shadow`, `releaseMode: research_only_conservation_shadow`, `approval.state: pending_expert_review`, and `clinicalUse: prohibited`. The backend activation guard must continue to reject this candidate for protected analyses. No environment setting or UI path may convert it to `research_ready`.

Promotion requires all of the following to be supplied in a separate, auditable approval event: independent expert review, reproducible replay from retained Kaggle Outputs, private Hugging Face artifact verification, held-out and stratified evaluation review, calibration review, limitation documentation, and an explicit release decision. The current task does not perform that promotion.

## References

[1] [NCBI ClinVar, “Accessing and using data in ClinVar”](https://www.ncbi.nlm.nih.gov/clinvar/docs/maintenance_use/)

[2] [ClinGen, “Calibration of computational tools for missense variant pathogenicity classification”](https://clinicalgenome.org/docs/calibration-of-computational-tools-for-missense-variant-pathogenicity-classification-and-clingen-recommendations-for-pp3-bp4-cri/)

[3] [Dias et al., “Toward trustable use of machine learning models of variant effects in the clinic”](https://pmc.ncbi.nlm.nih.gov/articles/PMC11639075/)
