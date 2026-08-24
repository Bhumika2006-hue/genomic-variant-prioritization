import { describe, expect, it } from "vitest";
import { illustrativeStories } from "./IllustrativeStories";

describe("illustrative workflow content", () => {
  it("labels every scenario as fictional product explanation rather than a customer claim", () => {
    const copy = illustrativeStories.map(story => `${story.label} ${story.boundary}`).join(" ").toLowerCase();
    expect(copy).toContain("not a customer case");
    expect(copy).toContain("illustrative workflow");
    expect(copy).not.toContain("testimonial");
    expect(copy).not.toContain("customer outcome");
  });
});
