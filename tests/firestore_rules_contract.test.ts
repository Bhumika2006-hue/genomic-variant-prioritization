import { readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";

const rules = readFileSync("firestore.rules", "utf8");

describe("Firestore tenancy policy", () => {
  it("uses an authenticated workspace-membership check before protected document access", () => {
    expect(rules).toContain("function workspaceMember(workspaceId)");
    expect(rules).toContain("exists(/databases/$(database)/documents/locus/variant-prioritization/workspaces/$(workspaceId)/members/$(request.auth.uid))");
    expect(rules).toContain("match /locus/variant-prioritization/workspaces/{workspaceId}");
  });

  it("blocks direct client writes to analyses, results, and audit events", () => {
    expect(rules).toMatch(/match \/analyses\/[\s\S]*?allow create: if false;[\s\S]*?allow update, delete: if false;/);
    expect(rules).toMatch(/match \/results\/[\s\S]*?allow write: if false;/);
    expect(rules).toMatch(/match \/auditEvents\/[\s\S]*?allow write: if false;/);
  });

  it("does not grant access to pre-existing top-level application collections", () => {
    expect(rules).not.toContain("match /workspaces/{workspaceId}");
    expect(rules).not.toContain("match /audit_events/");
    expect(rules).not.toContain("match /predictions/");
  });
});
