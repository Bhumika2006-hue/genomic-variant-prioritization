# System Architecture

The browser is a Vercel-hosted React application. Firebase Authentication is the mandatory shared identity layer; the browser receives an ID token only after sign-in. The browser never calls the heavy inference service directly. It calls an authenticated lightweight orchestration API, which validates the token, tenant membership, variant/HPO payload, idempotency key, and rate limits before dispatching a signed request to the Hugging Face Space.

| Component | Deployment target | Principal responsibility |
| --- | --- | --- |
| React scientific workspace | Vercel | Authenticated case workflows, intake, job status, ranked results, evidence, provenance, export and deletion controls. |
| Orchestration API | Render only when profiling warrants it | Firebase token verification, Firestore access, request validation, idempotency, audit events, secure inference dispatch. |
| Inference API | Hugging Face Space | Pinned model release loading, explicit missing-modality handling, multimodal scoring, calibrated uncertainty, evidence payloads, health/version checks. |
| ML workflows | Kaggle GPU execution | Reproducible source ingestion, feature construction, training, calibration, evaluation, ablations, release-manifest production. |
| Artifact registry | Private Hugging Face repositories | Dataset manifests, checkpoints, model weights, calibration assets, evaluation reports, and release metadata. |

Every inference result carries the model release ID, dataset release ID, input normalization version, feature availability map, generated timestamp, and mandatory expert-review notice. Inputs unsupported by the pinned model are rejected instead of being silently coerced. Inputs with absent structure, conservation, or phenotype data receive explicit modality flags; when allowed by release configuration, the sequence-only fallback path is recorded as a lower-evidence result.

