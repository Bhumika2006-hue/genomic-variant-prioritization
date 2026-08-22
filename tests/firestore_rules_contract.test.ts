import { readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";

const rules = readFileSync("firestore.rules", "utf8");
const firebaseClient = readFileSync("client/src/lib/firebase.ts", "utf8");

describe("Firestore tenancy policy", () => {
  it("preserves the shared project’s global default-deny browser policy", () => {
    expect(rules).toContain("match /{document=**}");
    expect(rules).toContain("allow read, write: if false;");
  });

  it("does not create any Locus browser-side access exception", () => {
    expect(rules).not.toContain("match /locus/");
    expect(rules).not.toContain("workspaceMember");
    expect(rules).not.toContain("allow read: if");
  });

  it("does not grant access to pre-existing top-level application collections", () => {
    expect(rules).not.toContain("match /workspaces/{workspaceId}");
    expect(rules).not.toContain("match /audit_events/");
    expect(rules).not.toContain("match /predictions/");
  });

  it("uses Firebase Authentication only in the browser client", () => {
    expect(firebaseClient).toContain('from "firebase/auth"');
    expect(firebaseClient).not.toContain('from "firebase/firestore"');
    expect(firebaseClient).not.toContain("getFirestore");
  });
});
