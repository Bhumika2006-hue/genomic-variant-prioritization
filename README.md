# Genomic Variant Prioritization

This repository implements an authenticated, reproducible research decision-support workspace for germline missense-variant and HPO phenotype analysis. The deployed release is a **sequence-only baseline** that ranks candidate variants using amino-acid substitution and capped protein position, then reports structure, conservation, and phenotype as explicit unreleased modalities. It includes temperature scaling, provenance, fallback states, and mandatory expert-review messaging; it does not currently make a multimodal clinical claim.

> **Clinical safety notice.** This system is research and clinical decision support software. It does not diagnose disease, replace a qualified professional, or establish clinical validity for a patient. Every result must be reviewed alongside accredited laboratory evidence and expert clinical judgment.

## Repository layout

| Path | Purpose |
| --- | --- |
| `client/` | Vercel-deployed React scientific workspace. |
| `services/inference/` | Consolidated Hugging Face Space FastAPI service for Firebase-verified orchestration, audit writes, signed internal dispatch, and pinned sequence-baseline inference. |
| `packages/contracts/` | Versioned JSON contracts shared across service boundaries. |
| `ml/` | Reproducible ingestion, preprocessing, training, calibration, evaluation, and artifact-release workflows. |
| `docs/` | Architecture, security, data provenance, operational, and clinical-safety documentation. |
| `.github/workflows/` | Quality checks and backend/model-only Hugging Face deployment automation. |

## Local setup

Copy `.env.example` to a local ignored environment file and configure the required provider values. The repository intentionally contains no credentials, tokens, Firebase Admin files, model weights, patient data, or generated datasets. Use provider secret stores for Vercel, Render, GitHub Actions, Kaggle, and Hugging Face.

The frontend requires Firebase web configuration at build time. The consolidated FastAPI service requires a Firebase Admin credential supplied through a protected environment variable or workload identity, a shared service-authentication secret, and a pinned Hugging Face model release. See `docs/architecture.md`, `docs/security.md`, and `docs/deployment-verification.md` before deployment.

## Release governance

Each model release is persisted with a lifecycle state, approval metadata, and modality-level coverage. Only releases in the `research_ready` state may run protected analysis inference. The active baseline records the sequence modality as available and structure, conservation, and phenotype as unreleased; this makes absence of evidence visible rather than silently substituting unvalidated features.

## Release requirements

A release requires passing frontend and Python tests, contract checks, secret scans, dependency checks, Firestore security-rule tests, deployment health checks, an immutable model/data release manifest, and manual validation of the mandatory expert-review messaging.
