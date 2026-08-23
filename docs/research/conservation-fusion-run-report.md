# Conservation Fusion Shadow Run Report

## Status

The private Kaggle run `anamitrasarkar007/locus-grch38-phylop-masked-fusion-shadow-v1` completed successfully on **2026-08-23**. Its retained output release is `clinvar-phylop100way-shadow-fusion-20260823-072035`. The output was checksum-validated locally and copied to dedicated **private** Hugging Face model and dataset repositories. It is a `shadow` release with `clinicalUse: false`, `activationAllowed: false`, and `approval.state: pending_expert_review`.

> **This result has not changed the deployed model.** The active service remains the pinned `research_only_sequence_baseline`, reports conservation as unreleased, and requires expert clinical review for every result.

## Inputs and provenance

| Input | Retained identifier | Control |
|---|---|---|
| Clinical labels and sequence fields | NCBI ClinVar GRCh38 germline missense records with criteria-provided or stronger review status | Conflicting, uncertain, unsupported, non-germline, non-SNV, and unparseable records excluded |
| Conservation feature | `clinvar-grch38-phylop100way-20260823-055932` | Pinned source manifest and SHA-256 retained; no live UCSC lookup during training or inference |
| Fusion candidate | `clinvar-phylop100way-shadow-fusion-20260823-072035` | Private, non-activatable shadow release only |
| Evaluation split | Deterministic gene-held-out folds | Folds 0–2 training, fold 3 calibration, fold 4 held out |

ClinVar explicitly states that its information is not intended for direct medical decision-making without genetics-professional review.[1] The release therefore remains research decision support only.

## Retained held-out evidence

| Measure | Masked sequence + phyloP fusion | Sequence-only ablation | Interpretation boundary |
|---|---:|---:|---|
| Held-out rows | 41,605 | 41,605 | Same held-out fold |
| AUROC | 0.9237 | 0.7742 | Research estimate only |
| AUPRC | 0.8406 | 0.6115 | Research estimate only |
| Brier score | 0.1020 | 0.1714 | Held-out calibration summary; not a clinical risk guarantee |
| Expected calibration error | 0.0132 | 0.0246 | Temperature scaling fitted only on fold 3 |
| Conservation score coverage | 99.9986% | Not applicable | Actual observed-score coverage; no score imputation |

The leakage report retained in the release recorded **zero** train-to-held-out gene, ClinVar VariationID, and gene-residue-position overlap. The training specification also requires no held-out threshold selection, preservation of all epoch checkpoints, and private evidence retention.[2] Nevertheless, computational predictions remain contributory evidence rather than standalone clinical classification, and model validation must address gene-level heterogeneity and circularity risks.[3] [4]

## Private retention verification

The following private repositories were verified after publication:

| Repository role | Private repository | Verified retained material |
|---|---|---|
| Model | `bhumika-tewari-282006/locus-clinvar-phylop-fusion-shadow` | Final fusion and ablation checkpoints; all ten epochs for both models; calibration, metrics, leakage report, manifest, and promotion gate |
| Dataset | `bhumika-tewari-282006/locus-clinvar-phylop-fusion-shadow-data` | Real merged training data; ClinVar provenance; pinned conservation manifest; metrics, leakage report, manifest, and promotion gate |

## Required before any future promotion

The built promotion gate expressly requires an independent expert review, held-out and gene-stratified evaluation review, calibration review, private artifact verification, and a separate governed `research_ready` decision. No activation configuration, endpoint, or release lifecycle was modified in this work. The private fusion output must not be used as a diagnostic result or incorporated as an additional independent line of evidence without a qualified review of its training-data provenance and scope.[3] [4]

## References

[1] [NCBI ClinVar, “Accessing and using data in ClinVar”](https://www.ncbi.nlm.nih.gov/clinvar/docs/maintenance_use/)

[2] [Locus conservation-fusion training specification](./conservation-fusion-training-spec.md)

[3] [ClinGen, “Calibration of computational tools for missense variant pathogenicity classification”](https://clinicalgenome.org/docs/calibration-of-computational-tools-for-missense-variant-pathogenicity-classification-and-clingen-recommendations-for-pp3-bp4-cri/)

[4] [Dias et al., “Toward trustable use of machine learning models of variant effects in the clinic”](https://pmc.ncbi.nlm.nih.gov/articles/PMC11639075/)
