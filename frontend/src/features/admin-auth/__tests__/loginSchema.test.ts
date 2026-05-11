/**
 * Schema-level unit tests for the admin login form.
 *
 * Anchors the rules from `slice-auth` Scenarios 11 / 12 against the
 * client-side Zod validator (PRD-007).
 */
import { describe, expect, it } from "vitest";

import { loginSchema } from "../schemas/loginSchema";

describe("loginSchema", () => {
  it("accepts a valid email/password pair", () => {
    const result = loginSchema.safeParse({
      email: "dpo@example.com",
      password: "Sup3rS3cret!",
    });
    expect(result.success).toBe(true);
  });

  it("rejects an empty email", () => {
    const result = loginSchema.safeParse({
      email: "",
      password: "Sup3rS3cret!",
    });
    expect(result.success).toBe(false);
    if (!result.success) {
      const issue = result.error.issues.find((i) => i.path[0] === "email");
      expect(issue).toBeDefined();
    }
  });

  it("rejects an email lacking the at-sign", () => {
    const result = loginSchema.safeParse({
      email: "not-an-email",
      password: "Sup3rS3cret!",
    });
    expect(result.success).toBe(false);
  });

  it("rejects a missing password", () => {
    const result = loginSchema.safeParse({
      email: "dpo@example.com",
      password: "",
    });
    expect(result.success).toBe(false);
    if (!result.success) {
      const issue = result.error.issues.find((i) => i.path[0] === "password");
      expect(issue).toBeDefined();
    }
  });

  it("rejects a non-string password (e.g. accidental numeric)", () => {
    const result = loginSchema.safeParse({
      email: "dpo@example.com",
      password: 12345,
    });
    expect(result.success).toBe(false);
  });
});
