# Security and Privacy Controls

The system is designed around tenant isolation. Workspace membership is authoritative server-side, every protected request verifies a Firebase ID token, and every case, analysis, result, export, or deletion operation checks workspace ownership and role. Firestore client rules deny access by default and allow a user only to read documents for workspaces where a membership document confirms access. Privileged updates and audit-event writes go through the orchestration service.

No patient identifiers, full VCFs, credentials, raw Firebase Admin keys, model-private assets, or API tokens may be included in logs, commits, public repositories, test snapshots, error messages, or frontend bundles. Logs use redacted request identifiers, workspace/case IDs, release IDs, event actions, and bounded error categories. Long-lived payload retention is opt-in and must be reflected in case-level retention metadata.

The product is not a medical device and does not autonomously diagnose. Results include a persistent expert-review warning, uncertainty/OOD flags, data availability indicators, release provenance, and an abstention state for unsupported analyses.

