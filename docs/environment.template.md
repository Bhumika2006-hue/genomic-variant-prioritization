# Environment Configuration Template

This project intentionally does not commit a `.env.example` file because the managed environment protects environment-file paths. The table below is the source-controlled, non-secret equivalent. Configure actual values exclusively in Vercel, Hugging Face Spaces, Kaggle Secrets, GitHub Actions Secrets, or the local ignored environment store.

| Variable | Required by | Value source | Client visibility |
| --- | --- | --- | --- |
| `VITE_FIREBASE_API_KEY` | Vercel frontend | Firebase web configuration | Browser-visible Firebase configuration |
| `VITE_FIREBASE_AUTH_DOMAIN` | Vercel frontend | Firebase web configuration | Browser-visible Firebase configuration |
| `VITE_FIREBASE_PROJECT_ID` | Vercel frontend / services | Firebase project | Browser-visible in frontend; validated server-side |
| `VITE_FIREBASE_STORAGE_BUCKET` | Vercel frontend | Firebase web configuration | Browser-visible Firebase configuration |
| `VITE_FIREBASE_MESSAGING_SENDER_ID` | Vercel frontend | Firebase web configuration | Browser-visible Firebase configuration |
| `VITE_FIREBASE_APP_ID` | Vercel frontend | Firebase web configuration | Browser-visible Firebase configuration |
| `VITE_FIREBASE_MEASUREMENT_ID` | Vercel frontend | Firebase web configuration | Browser-visible Firebase configuration |
| `VITE_ORCHESTRATOR_BASE_URL` | Vercel frontend | Authenticated Hugging Face Space URL | Browser-visible API origin |
| `FIREBASE_ADMIN_CREDENTIALS_JSON` | Hugging Face Space | Firebase Admin service account | Secret; server only |
| `FIREBASE_PROJECT_ID` | Hugging Face Space | Firebase project | Server only |
| `INTERNAL_INFERENCE_URL` | Hugging Face Space | Same Space internal inference URL | Server only |
| `ORCHESTRATOR_TO_INFERENCE_SECRET` | Hugging Face Space | Generated HMAC secret for internal route | Secret; server only |
| `HF_MODEL_REPO_ID` | Hugging Face inference | Private Hugging Face model repository | Server only |
| `HF_MODEL_REVISION` | Hugging Face inference | Validated immutable release revision | Server only |
| `DATASET_RELEASE_ID` | Hugging Face inference | Validated private dataset release | Server only |
| `MODEL_RELEASE_LIFECYCLE_STATE` | Hugging Face inference | `research_ready` only for an activatable release | Server only |
| `MODEL_RELEASE_APPROVAL_STATE` | Hugging Face inference | Documented scientific-review state | Server only |
| `MODEL_RELEASE_APPROVAL_REFERENCE` | Hugging Face inference | Immutable review or release reference | Server only |
| `MODEL_CALIBRATION_ARTIFACT` | Hugging Face inference | Pinned calibration artifact path within the release | Server only |
| `MODEL_CALIBRATION_VALIDATION_SPLIT` | Hugging Face inference | Evaluation split used for calibration | Server only |
| `CONSERVATION_SHADOW_ENABLED` | Shadow research candidate only | `false` for the active sequence-only baseline; explicit `true` only in an isolated shadow environment | Server only |
| `CONSERVATION_SHADOW_RELEASE_MODE` | Shadow research candidate only | Literal `shadow`; prevents lookup from running as a protected release | Server only |
| `CONSERVATION_ARTIFACT_DIRECTORY` | Shadow research candidate only | Locally staged, checksum-validated private artifact directory; never a remote request URL | Server only |
| `CONSERVATION_ARTIFACT_RELEASE_ID` | Shadow research candidate only | Pinned private artifact release identifier | Server only |
| `HF_TOKEN` / `HF_SPACE_TOKEN` | Kaggle, CI, Hugging Face | Fine-grained Hugging Face token | Secret; never commit |
| `VERCEL_TOKEN` | Vercel deployment automation | Vercel API token | Secret; never commit |
