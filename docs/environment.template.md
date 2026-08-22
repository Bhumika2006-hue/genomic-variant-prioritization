# Environment Configuration Template

This project intentionally does not commit a `.env.example` file because the managed environment protects environment-file paths. The table below is the source-controlled, non-secret equivalent. Configure actual values exclusively in Vercel, Render, Hugging Face Spaces, Kaggle Secrets, GitHub Actions Secrets, or the local ignored environment store.

| Variable | Required by | Value source | Client visibility |
| --- | --- | --- | --- |
| `VITE_FIREBASE_API_KEY` | Vercel frontend | Firebase web configuration | Browser-visible Firebase configuration |
| `VITE_FIREBASE_AUTH_DOMAIN` | Vercel frontend | Firebase web configuration | Browser-visible Firebase configuration |
| `VITE_FIREBASE_PROJECT_ID` | Vercel frontend / services | Firebase project | Browser-visible in frontend; validated server-side |
| `VITE_FIREBASE_STORAGE_BUCKET` | Vercel frontend | Firebase web configuration | Browser-visible Firebase configuration |
| `VITE_FIREBASE_MESSAGING_SENDER_ID` | Vercel frontend | Firebase web configuration | Browser-visible Firebase configuration |
| `VITE_FIREBASE_APP_ID` | Vercel frontend | Firebase web configuration | Browser-visible Firebase configuration |
| `VITE_FIREBASE_MEASUREMENT_ID` | Vercel frontend | Firebase web configuration | Browser-visible Firebase configuration |
| `VITE_ORCHESTRATOR_BASE_URL` | Vercel frontend | Render service URL | Browser-visible API origin |
| `FIREBASE_ADMIN_CREDENTIALS_JSON` | Render orchestration service | Firebase Admin service account | Secret; server only |
| `FIREBASE_PROJECT_ID` | Render orchestration service | Firebase project | Server only |
| `INFERENCE_BASE_URL` | Render orchestration service | Hugging Face Space URL | Server only |
| `ORCHESTRATOR_TO_INFERENCE_SECRET` | Render and Hugging Face | Generated shared HMAC secret | Secret; server only |
| `HF_MODEL_REPO_ID` | Hugging Face inference | Private Hugging Face model repository | Server only |
| `HF_MODEL_REVISION` | Hugging Face inference | Validated immutable release revision | Server only |
| `DATASET_RELEASE_ID` | Hugging Face inference | Validated private dataset release | Server only |
| `HF_TOKEN` / `HF_SPACE_TOKEN` | Kaggle, CI, Hugging Face | Fine-grained Hugging Face token | Secret; never commit |
| `RENDER_API_KEY` | Render deployment automation | Render API token | Secret; never commit |
| `VERCEL_TOKEN` | Vercel deployment automation | Vercel API token | Secret; never commit |

