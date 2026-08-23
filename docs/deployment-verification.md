# Production Deployment Verification

## Verified topology

| Component | Production endpoint | Verification state |
| --- | --- | --- |
| Frontend | `https://genomic-variant-prioritization.vercel.app` | Served the configured backend origin and the `X-Locus-Id-Token` client contract. |
| Authenticated inference backend | `https://bhumika-tewari-282006-locus-variant-prioritizati-ae2eff5.hf.space` | Healthy, pinned to the published sequence-only research release, and configured for the Firestore Enterprise `default` database. |
| Persistence | Firebase project `cabbage-guard`, `default` Firestore Enterprise database | Server-mediated access under `locus/variant-prioritization`; browser Firestore access remains denied. |

## Verification performed

On **2026-08-23**, a disposable Firebase user was created solely for the smoke test and deleted in a `finally` block after execution. The test used synthetic non-clinical content and confirmed the following sequence against the deployed backend.

| Lifecycle checkpoint | Result |
| --- | --- |
| Backend health and pinned model release | Passed |
| Vercel-origin CORS preflight with `X-Locus-Id-Token` | Passed |
| Firebase ID-token verification | Passed |
| Workspace creation and listing | Passed |
| Case creation in tenant-scoped workspace | Passed |
| Signed analysis submission and status polling | Passed |
| Sequence-only result retrieval with pinned provenance | Passed |
| Mandatory expert-review flag | Present and `true` |
| Export creation and redacted audit listing | Passed |
| Case deletion | Passed |
| Temporary Firebase user removal | Passed |

## Repeatable smoke-test command

The repository includes `scripts/run_live_smoke.py`. Supply the four values through a local secret manager or CI secret store; do not add them to a file or commit history.

```bash
LOCUS_SMOKE_BACKEND_URL=https://<space>.hf.space \
LOCUS_SMOKE_FRONTEND_ORIGIN=https://<site>.vercel.app \
LOCUS_SMOKE_FIREBASE_WEB_API_KEY=<firebase-web-api-key> \
LOCUS_SMOKE_FIREBASE_ADMIN_CREDENTIALS_JSON="$(cat /secure/path/firebase-admin.json)" \
python3 scripts/run_live_smoke.py
```

The script creates a uniquely named temporary Firebase user and synthetic Locus workspace/case, then removes the temporary user after the test. It does not submit clinical data.

## Runtime safeguards

The backend initializes Firebase Admin before verifying requests. It verifies signed Firebase ID tokens cryptographically on every protected request. Revocation checks can be enabled using `FIREBASE_CHECK_REVOKED=true`; the hosted default is disabled because the Space runtime cannot reliably perform the additional revocation-network call. Token expiry and signature validation remain mandatory.

The service targets the active Firestore Enterprise database identifier, `default`. This is intentionally distinct from the absent Firestore `(default)` resource path. No unrelated Firebase data, collections, or users were modified during configuration or verification.

> **Clinical limitation:** Locus is research decision support. The deployed release is a sequence-only baseline; structure, conservation, and phenotype are reported as unavailable rather than inferred. Every output requires qualified genetics-professional review alongside laboratory and clinical evidence.
