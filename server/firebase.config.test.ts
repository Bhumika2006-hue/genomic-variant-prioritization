import { describe, expect, it } from "vitest";

describe("Firebase web configuration", () => {
  it("is accepted by the Firebase Identity Toolkit without creating or changing an account", async () => {
    const apiKey = process.env.VITE_FIREBASE_API_KEY;

    expect(apiKey).toBeTruthy();

    const response = await fetch(
      `https://identitytoolkit.googleapis.com/v1/accounts:signInWithPassword?key=${encodeURIComponent(apiKey!)}`,
      {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify({}),
      },
    );

    const payload = (await response.json()) as { error?: { message?: string } };
    expect(payload.error?.message).not.toMatch(/API_KEY_INVALID|PROJECT_NOT_FOUND|PERMISSION_DENIED/i);
    expect(response.status).toBe(400);
    expect(payload.error?.message).toMatch(/MISSING_EMAIL|MISSING_PASSWORD|INVALID_EMAIL/i);
  });
});
