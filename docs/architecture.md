# System Architecture

The browser is a Vercel-hosted React application. Firebase Authentication is the mandatory shared identity layer; the browser receives an ID token only after sign-in. The browser never calls the inference route directly. It calls the authenticated Hugging Face backend, which validates the Firebase token, tenant membership, variant/HPO payload, idempotency key, and rate limits before invoking the internal signed inference route.

| Component | Deployment target | Principal responsibility |
| --- | --- | --- |
| React scientific workspace | Vercel | Authenticated case workflows, intake, job status, ranked results, evidence, provenance, export and deletion controls. |
| Authenticated backend | Hugging Face Space | Firebase token verification, Firestore access, request validation, idempotency, audit events, and secure internal inference dispatch. |
| Internal inference route | Same Hugging Face Space | Pinned model release loading, explicit missing-modality handling, research-only sequence scoring, provenance payloads, and health/version checks. |
| ML workflows | Kaggle GPU execution | Reproducible source ingestion, feature construction, training, calibration, evaluation, ablations, release-manifest production. |
| Artifact registry | Private Hugging Face repositories | Dataset manifests, checkpoints, model weights, calibration assets, evaluation reports, and release metadata. |

Every inference result carries the model release ID, dataset release ID, input normalization version, feature availability map, generated timestamp, and mandatory expert-review notice. Inputs unsupported by the pinned model are rejected instead of being silently coerced. Inputs with absent structure, conservation, or phenotype data receive explicit modality flags; when allowed by release configuration, the sequence-only fallback path is recorded as a lower-evidence result.

