# Firebase Console Findings

On 22 August 2026, the user’s connected browser was open at `https://console.firebase.google.com/u/0/project/cabbage-guard/overview` for the Firebase project displayed as **cabbageguard** with project ID **cabbage-guard**. The Overview dashboard showed existing Firestore read and write activity, confirming that Firestore is already in use by shared applications.

The project navigation exposed both **Firestore** and **Authentication**. The Firestore destination did not complete navigation during the initial click, so the actual Firestore database identifier and existing collection names remain to be confirmed through the Firestore console. The user stated that the database name differs from the Firebase project name; no database name was visible on the Overview screen.

The active Firestore database is **`default`** in **`asia-south1`**. Its existing top-level collections include **`audit_events`**, **`predictions`**, **`workspace_members`**, and **`workspaces`**, which are already used by other applications. The sample `audit_events` records include workspace-scoped activity from a different app.

The application must therefore **not** create or match global `workspaces`, `cases`, `analyses`, `results`, or `audit_events` collections. Instead, every Locus document will reside below the dedicated top-level collection **`locus`**, e.g. `locus/{tenant}/workspaces/{workspaceId}` with further subcollections. Firestore rules must add access policy only for `/locus/{document=**}` and leave every existing shared path unchanged.

The currently published database rules are a global default deny:

```text
match /{document=**} {
  allow read, write: if false;
}
```

This confirms that the other applications use privileged server-side access rather than direct client reads. The Locus application will preserve that baseline and will add no client permissions until its own isolated collection paths and rules have been fully tested.

The Locus-only rule has been entered in the console editor after explicit user confirmation. The current Firebase Console view did not expose a publish action in the browser automation surface, so deployment status remains **unconfirmed**. No existing shared documents or Authentication users have been modified.
