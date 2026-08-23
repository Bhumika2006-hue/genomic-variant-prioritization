# Locus Final Engineering Closeout

**Closeout date:** 2026-08-23  
**Production role:** Secure germline missense-variant research decision support  
**Active release:** `research_only_sequence_baseline`

## Scope closed

The Locus engineering scope is complete. The deployed Vercel workspace requires Firebase authentication, delegates protected computation to the Hugging Face backend, keeps Firestore operations server-mediated under the isolated `locus/variant-prioritization` namespace, and preserves export, audit, retention, and deletion controls.

The deployed backend remains the pinned **sequence-only** release. Conservation, phenotype, and structure are explicitly marked unreleased in active result provenance. The newer phyloP conservation artifact and masked sequence-plus-phyloP model are private retained research assets only; neither is configured for protected inference or production activation.

## Final verification evidence

| Verification area | Result | Evidence |
|---|---|---|
| Repository integrity | Pass | Working tree clean before closeout verification; remote `github/main` matched the checked commit; no generated model/data artifacts or credentials tracked |
| Backend health | Pass | `/health` returned `ready`, `releaseMode: research_only_sequence_baseline`, lifecycle `research_ready`, and conservation `unreleased` |
| Authenticated production lifecycle | Pass | Temporary Firebase user created and deleted; CORS, workspace, case, signed analysis, result, export, audit events, and deletion all completed successfully |
| Local quality matrix | Pass | 4 orchestrator tests, 23 inference tests, 13 ML tests, 9 Vitest tests, TypeScript check, production build, Python compilation, and strict real-artifact validation passed |
| CI and backend synchronization | Pass | GitHub Quality and Hugging Face synchronization workflows passed for commit `4fc0912e` |
| Conservation artifact retention | Pass | Private dataset repository contains the validated Parquet, source manifest, build report, and dataset card |
| Fusion shadow retention | Pass | Private model and dataset repositories contain final and epoch checkpoints, calibration, metrics, leakage report, source manifests, and the non-activation promotion gate |

## Production and research boundary

| Asset | Status | Allowed use |
|---|---|---|
| Sequence-only baseline | Active, `research_ready` | Protected research analyses with mandatory expert-review messaging |
| GRCh38 phyloP100way artifact | Private, offline, source-validated | Local shadow lookup and reproducible research only |
| Sequence-plus-phyloP masked fusion | Private, `shadow`, `clinicalUse: false` | Offline research comparison only |
| Fusion promotion record | Implemented but unused | Future qualified human governance only; it has no automatic activation behavior |

> **No multimodal or fusion probability is active in production.** The shadow candidate remains `pending_expert_review` and cannot satisfy the active release guard. This is an intentional closeout boundary, not a failed deployment.

## Deferred external clinical-governance work

An independent qualified genetics-professional review has **not** been performed, and no review or promotion is claimed. Per the project closeout decision, that external clinical-governance process is deferred because the fusion asset is not being activated. If a future owner chooses to promote the asset, they must use `docs/research/fusion-shadow-expert-review-template.md`, validate the supplied decision with `ml/scripts/validate_promotion_decision.py`, complete a separate controlled activation review, and repeat the full production verification. Until then, the baseline remains the only deployable release.
