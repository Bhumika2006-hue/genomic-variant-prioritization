# Expert Review Record Template: Conservation Fusion Shadow Release

> **Use only for independent review by a qualified genetics professional.** This template records a review decision; it neither deploys nor activates a model, and it cannot override the protected release lifecycle guard.

## Release under review

| Field | Required value |
|---|---|
| Release identifier | `clinvar-phylop100way-shadow-fusion-20260823-072035` |
| Lifecycle at review | `shadow` |
| Clinical-use status | Prohibited |
| Core evidence | Private model/dataset artifacts, held-out metrics, calibration, leakage report, source manifests, and [fusion shadow run report](./conservation-fusion-run-report.md) |

## Qualified independent reviewer declaration

The reviewer must enter a non-public reference, attest to independence from the development decision, identify their role as a qualified genetics professional, and provide a timezone-aware review date. Personal or patient identifiers must not be inserted into the record.

| Mandatory attestation | Reviewer confirmation |
|---|---|
| Held-out evaluation reviewed | ☐ |
| Calibration reviewed | ☐ |
| Leakage report reviewed | ☐ |
| Training-data and artifact provenance reviewed | ☐ |
| Clinical-scope limitations reviewed | ☐ |
| Private artifact verification reviewed | ☐ |

## Decision

The reviewer may select only one outcome: `approved_for_research_ready_consideration`, `requires_more_evidence`, or `rejected`. An approval is **not** an activation instruction. It only permits a separate governance authority to consider a documented lifecycle decision. The decision must state limitations, intended research scope, and the evidence references considered.

## Governance authority decision

The decision record must cite the review reference, retain `activationPerformed: false`, and be validated against `locus_ml.promotion.GovernedPromotionDecision`. A distinct, documented configuration action and full regression/deployment verification would still be required before any `research_ready` activation. Until then, production remains the sequence-only baseline.
