# Genomic Variant Prioritization

This repository implements an authenticated, reproducible decision-support workspace for germline missense-variant and HPO phenotype analysis. It ranks candidate variants with structured structure, conservation, and phenotype evidence; calibrated uncertainty; explicit fallback states; provenance; and mandatory expert-review messaging.

> **Clinical safety notice.** This system is research and clinical decision support software. It does not diagnose disease, replace a qualified professional, or establish clinical validity for a patient. Every result must be reviewed alongside accredited laboratory evidence and expert clinical judgment.

## Repository layout

| Path | Purpose |
| --- | --- |
| `client/` | Vercel-deployed React scientific workspace. |
| `services/orchestrator/` | Lightweight authenticated FastAPI service for validation, job coordination, audit writes, and inference dispatch. |
| `services/inference/` | Hugging Face Space FastAPI service for multimodal model loading and inference. |
| `packages/contracts/` | Versioned JSON contracts shared across service boundaries. |
| `ml/` | Reproducible ingestion, preprocessing, training, calibration, evaluation, and artifact-release workflows. |
| `docs/` | Architecture, security, data provenance, operational, and clinical-safety documentation. |
| `.github/workflows/` | Quality checks and backend/model-only Hugging Face deployment automation. |

## Local setup

Copy `.env.example` to a local ignored environment file and configure the required provider values. The repository intentionally contains no credentials, tokens, Firebase Admin files, model weights, patient data, or generated datasets. Use provider secret stores for Vercel, Render, GitHub Actions, Kaggle, and Hugging Face.

The frontend requires Firebase web configuration at build time. The FastAPI services require a Firebase Admin credential supplied through a protected environment variable or workload identity, a shared service-authentication secret, and a pinned Hugging Face model release. See `docs/architecture.md` and `docs/security.md` before deployment.

## Release requirements

A release requires passing frontend and Python tests, contract checks, secret scans, dependency checks, Firestore security-rule tests, deployment health checks, an immutable model/data release manifest, and manual validation of the mandatory expert-review messaging.

