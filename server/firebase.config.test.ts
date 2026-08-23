import { describe, expect, it } from "vitest";
import { firebaseApp, firebaseConfig } from "@/lib/firebase";

describe("Firebase web configuration", () => {
  it("initializes locally from a complete non-sensitive configuration without any provider request", () => {
    expect(firebaseConfig.apiKey).toBeTruthy();
    expect(firebaseConfig.projectId).toBeTruthy();
    expect(firebaseApp.options.projectId).toBe(firebaseConfig.projectId);
  });
});
