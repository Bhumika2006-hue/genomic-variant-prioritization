import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it, vi } from "vitest";
import { Router } from "wouter";

vi.mock("@/hooks/useFirebaseAuth", () => ({
  useFirebaseAuth: () => ({
    user: { displayName: "Research owner", email: "owner@example.invalid" },
    logout: vi.fn(),
  }),
}));

import { ScientificShell } from "./ScientificShell";

describe("ScientificShell", () => {
  it("keeps an accessible workspace-navigation trigger available for small screens", () => {
    const markup = renderToStaticMarkup(
      <Router ssrPath="/workspace">
        <ScientificShell><div>Workspace content</div></ScientificShell>
      </Router>,
    );

    expect(markup).toContain('aria-label="Open workspace navigation"');
    expect(markup).toContain("Workspace content");
    expect(markup).toContain("max-w-[calc(100vw-10rem)]");
    expect(markup).toContain("overflow-x-clip");
    expect(markup).toContain("justify-between gap-2");
  });
});
