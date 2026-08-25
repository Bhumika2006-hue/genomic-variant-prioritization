import React from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it, vi } from "vitest";
import { Router as WouterRouter } from "wouter";

vi.mock("@/hooks/useFirebaseAuth", () => ({
  useFirebaseAuth: () => ({ user: null, loading: false, signIn: vi.fn(), register: vi.fn(), logout: vi.fn(), error: null }),
}));

import App from "./App";

function renderRoute(path: string) {
  return renderToStaticMarkup(<WouterRouter ssrPath={path}><App /></WouterRouter>);
}

describe("public and protected application routes", () => {
  it("renders the public product landing at the root route", () => {
    const markup = renderRoute("/");
    expect(markup).toContain("From variant signal");
    expect(markup).toContain("thoughtful");
    expect(markup).toContain('href="/access"');
  });

  it("keeps the secure-entry route behind the unauthenticated access gate", () => {
    const markup = renderRoute("/access");
    expect(markup).toContain("Secure access");
    expect(markup).toContain("Continue to your evidence workspace");
    expect(markup).not.toContain("Variant evidence, structured for review.");
  });

  it("renders the public organization and illustrative-workflow routes without protected workspace content", () => {
    const contact = renderRoute("/contact");
    const stories = renderRoute("/stories");
    expect(contact).toContain("Organization contact");
    expect(contact).toContain("Authenticated intake");
    expect(stories).toContain("Illustrative review workflows");
    expect(stories).toContain("not a customer case");
  });

  it("keeps organization contact and contact-review flows behind the authenticated workspace boundary", () => {
    const markup = renderRoute("/organization-contact");
    const reviewMarkup = renderRoute("/organization-requests");
    expect(markup).toContain("Secure access");
    expect(markup).not.toContain("Organization details");
    expect(reviewMarkup).toContain("Secure access");
    expect(reviewMarkup).not.toContain("Respond with care and clear boundaries.");
  });
});
