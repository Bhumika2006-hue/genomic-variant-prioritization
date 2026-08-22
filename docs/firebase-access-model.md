# Firebase Access Model

## Decision

Locus uses the shared Firebase project **`cabbage-guard`** and the **`default`** Firestore database in a **server-mediated** model. The published Firestore rule remains the shared project’s global default-deny policy:

```text
match /{document=**} {
  allow read, write: if false;
}
```

The browser uses Firebase **Authentication only**. It obtains an ID token and calls the Locus orchestration service over HTTPS. That service verifies the token, performs role checks, and uses the Firebase Admin SDK for Firestore access. Server-side writes are structurally restricted by this codebase to `locus/variant-prioritization/workspaces/{workspaceId}/…`; they never use shared global collection names such as `workspaces`, `audit_events`, `predictions`, or `workspace_members`.

| Boundary | Browser client | Orchestration service |
| --- | --- | --- |
| Firebase Authentication | Firebase Auth SDK | Verifies signed ID tokens |
| Firestore | No SDK import; globally denied by rules | Firebase Admin SDK only |
| Shared collections | No read or write route | Never referenced by repository paths |
| Locus hierarchy | No direct client route | `locus/variant-prioritization/workspaces/...` only |

This approach is intentional because the Firebase project is shared by multiple production applications. It avoids globally loosening rules for any path and keeps all authorization decisions in the audited backend contract.
