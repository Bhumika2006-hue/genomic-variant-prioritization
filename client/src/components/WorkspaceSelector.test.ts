import { describe, expect, it } from "vitest";
import { isWorkspaceNameValid, normalizeWorkspaceName } from "./WorkspaceSelector";

describe("workspace naming", () => {
  it("normalizes readable workspace names", () => {
    expect(normalizeWorkspaceName("  Northstar   Research ")).toBe("Northstar Research");
  });

  it("accepts bounded workspace names and rejects empty values", () => {
    expect(isWorkspaceNameValid("Variant review team")).toBe(true);
    expect(isWorkspaceNameValid(" ")).toBe(false);
    expect(isWorkspaceNameValid("A")).toBe(false);
  });
});
