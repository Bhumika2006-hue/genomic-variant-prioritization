import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { Router as WouterRouter } from "wouter";
import PublicLanding, { publicLandingPrinciples, publicLandingSecureEntryPath, publicLandingSteps } from "./PublicLanding";

describe("public landing content", () => {
  it("keeps the public product narrative focused on research review rather than implementation details", () => {
    const copy = [...publicLandingPrinciples, ...publicLandingSteps].map(item => `${item.title} ${item.copy}`).join(" ").toLowerCase();
    expect(copy).toContain("evidence");
    expect(copy).toContain("review");
    expect(copy).not.toContain("github");
    expect(copy).not.toContain("api");
  });

  it("presents a complete three-step review flow", () => {
    expect(publicLandingSteps.map(step => step.number)).toEqual(["01", "02", "03"]);
  });

  it("keeps the public call to action on the explicit Firebase-protected entry route", () => {
    expect(publicLandingSecureEntryPath).toBe("/access");
  });

  it("routes every visible workspace-entry control to the shared secure-access path", () => {
    const markup = renderToStaticMarkup(
      createElement(WouterRouter, { ssrPath: "/" }, createElement(PublicLanding)),
    );
    expect(markup.match(/href="\/access"/g)).toHaveLength(3);
  });
});
