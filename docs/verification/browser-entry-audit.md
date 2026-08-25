# Connected-browser entry audit

- The live landing page opened successfully in the connected browser on 25 August 2026.
- The primary **Start in the workspace** action navigated to `/access`, where the mandatory sign-in form was shown.
- The header **Enter workspace** control rendered on the same landing page, but direct coordinate testing was interrupted by the browser integration reporting a stale interaction index. Its destination remains pending DOM and post-deployment verification.
- The public navigation links for the workflow and contact pages rendered in the connected browser.

The illustrative-workflow route was also opened successfully in the connected browser. Its visible **Enter workspace** control navigated to `/access`, where the sign-in form rendered and protected workspace content remained unavailable. The current hosted public bundle predates the new plain-language copy refinement; its updated review-copy verification is therefore pending deployment.

The public organization-contact page rendered successfully in the connected browser. Its visible **Continue securely** action also navigated to `/access`; no organization-request form was exposed before sign-in.

Direct navigation to both `/organization-contact` and `/app` in the connected browser rendered the secure-access form instead of protected content, confirming that those routes enforce the signed-in boundary.

After sign-in, the authenticated Evidence and Releases sections rendered successfully in the connected browser and displayed their expected review-boundary content. The current hosted bundle still contains the earlier technical wording in these sections; the completed plain-language update is pending release synchronization and post-deployment browser verification.

The authenticated Workspace and Cases sections also rendered in the connected browser without modifying user data. The account had no active Locus workspace selected, so the app correctly presented an empty-state prompt rather than exposing case content or enabling any changes.

After synchronization, the connected browser loaded the revised authenticated Overview, Evidence, and Releases pages. The prior internal execution and fallback wording was replaced with research-review language, and the pages remained readable and functional.

The deployed Workspace page, reviewer-invitation acceptance page, and new-analysis page were then inspected in the connected browser. Each rendered successfully with the revised plain-language wording. No invitation was accepted, no case was created, and no evidence was submitted during these checks.

The authenticated organization-contact route was verified after sign-in. Its protected request form rendered with the required no-patient-data acknowledgement and was not submitted.

Because the connected account had no active Locus workspace, workspace-dependent actions were rechecked through the committed disposable production smoke test. The test created and listed a temporary workspace, created a synthetic non-clinical case, completed an analysis, verified expert-review and record metadata, created an export, confirmed audit events, deleted the case, and removed the temporary Firebase user. The live backend reported ready and accepted the Vercel browser origin for CORS.
