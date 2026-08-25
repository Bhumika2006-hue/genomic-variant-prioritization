# Functional release verification

The signed-in owner flow was verified in the connected browser. A new **Locus Research Workspace** was created and became active; the case registry then exposed first-case creation. Non-clinical verification cases were created with explicit no-clinical-data labels to confirm the persisted workspace and case lifecycle.

The live case-response contract initially exposed a deployment-runtime mismatch: the synchronized Space source contained the correct fields, while its live process still served the older response. The Space was restarted from the synchronized source. A disposable authenticated production probe then confirmed that newly created cases return their `description` and `retentionDays` values. The browser registry subsequently rendered the saved note and the 30-day retention setting.

After the restart, a fresh browser-created **Post-fix immediate rendering verification** case was created with a non-clinical note and a 21-day retention setting. Its note and retention rendered immediately in the registry before any browser refresh, closing the case-response verification gap.

Organization-contact triage was verified with the configured designated reviewer. The signed-in owner browser loaded the restricted queue successfully. A disposable production verifier proved that a non-reviewer receives a 403 response, the designated reviewer can list a temporary authenticated request, and the reviewer can archive it. The temporary requester account was removed; the request remains archived as a governance audit record.

Availability monitoring was verified with a successful scheduled workflow run, a safe manually simulated failure that opened one `locus-availability` issue, and a subsequent healthy run that automatically added a recovery comment and closed that issue. The monitored endpoints remained healthy throughout; no live service was intentionally disrupted.

The final cross-flow pass confirmed all five required signals together: the signed-in owner retained **Locus Research Workspace** as the active scope; the fresh post-fix case rendered its note and 21-day retention immediately; the designated reviewer queue loaded and displayed the archived non-clinical verification request; the disposable verifier had confirmed a non-reviewer receives a 403 response; and the availability recovery workflow was completed successfully with its controlled owner alert closed.
