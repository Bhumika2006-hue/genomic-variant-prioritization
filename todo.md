# Project TODO

- [x] Establish a secret-safe monorepo layout for the Vercel frontend, lightweight orchestration API, heavy Hugging Face inference service, ML workflows, contracts, and deployment documentation.
- [x] Add repository-wide configuration: `.gitignore`, `.env.example` placeholders, secret-scanning rules, dependency review configuration, code-quality scripts, and contributor documentation.
- [ ] Identify the correct shared Firebase project and Firestore database in the user’s Firebase console, then scope this application’s collections and deploy only the corresponding restrictive rules.
- [ ] Preserve all existing shared-Firebase applications by isolating Locus data under a dedicated top-level namespace and by making no changes to unrelated Firestore collections, Authentication users, or rule paths.
- [ ] Implement Firebase Authentication as the mandatory shared identity provider, including frontend sign-in state and server-side Firebase ID-token verification.
- [ ] Define Firestore security rules and tenant-isolated workspace, membership, case, analysis, result, model-release, export, deletion, and immutable audit-event data contracts.
- [ ] Implement role-aware workspace and case APIs with ownership checks, idempotency keys, retention/deletion controls, and redacted structured audit events.
- [ ] Build normalized germline missense-variant and HPO phenotype intake/import validation with actionable errors and no anonymous analysis path.
- [ ] Implement asynchronous authenticated analysis submission, job tracking, resilient status retrieval, and explicit missing-modality and sequence-only fallback states.
- [ ] Create the Python FastAPI heavy inference contract with structured multimodal inputs, result payloads, model/data release provenance, expert-review safety messaging, and health/version endpoints.
- [ ] Implement reusable structural, conservation, phenotype, fusion, uncertainty, explanation, and fallback modules with model release configuration.
- [ ] Build reproducible ingestion, preprocessing, training, calibration, benchmark, ablation, Kaggle, Hugging Face artifact publication, and release-manifest workflows.
- [ ] Build the polished responsive scientific workspace: protected navigation, workspaces, cases, intake, analysis progress, ranked variants, evidence detail, uncertainty, attributions, counterfactuals, provenance, export, audit/privacy controls, and expert-review warning.
- [ ] Apply the warm-neutral, editorial scientific design system with accessible contrast, high-legibility typography, keyboard support, responsive tables, sub-300ms microinteractions, and reduced-motion support.
- [ ] Add Vitest, Python unit, API contract, security-rule emulator, and end-to-end smoke coverage for authentication, authorization, tenancy, imports, analysis, fallbacks, provenance, deletion, and export.
- [ ] Add GitHub Actions for lint/type/test/security checks and backend/model-only Hugging Face synchronization with strict path filters and deployment health checks.
- [ ] Configure Vercel frontend deployment, Hugging Face Space inference deployment, optional Render lightweight API deployment, and provider secret settings without committing credentials.
- [ ] Run build, unit, security, visual, deployment, and clean-release verification; document results, rollback, and clinical decision-support limitations.
