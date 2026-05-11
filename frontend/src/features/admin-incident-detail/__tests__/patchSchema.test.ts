/**
 * Schema-level unit tests for the detail PATCH form.
 *
 * Pins the load-bearing PRD-033 conditional rule against the same
 * fixture data the backend Scenario 16/17 use, so drift between the two
 * sides surfaces immediately.
 */
import { describe, expect, it } from "vitest";

import {
  PATCH_DATE_FUTURE_MSG,
  PATCH_DATE_REQUIRED_MSG,
  patchSchema,
} from "../schemas/patchSchema";

/** Format a `Date` into the schema's expected `YYYY-MM-DD` string. */
function isoDate(date: Date): string {
  const yyyy = date.getFullYear();
  const mm = String(date.getMonth() + 1).padStart(2, "0");
  const dd = String(date.getDate()).padStart(2, "0");
  return `${yyyy}-${mm}-${dd}`;
}

describe("patchSchema", () => {
  it("rejects supervisory_authority_notified=true with no date", () => {
    const result = patchSchema.safeParse({
      supervisory_authority_notified: true,
    });
    expect(result.success).toBe(false);
    if (!result.success) {
      const issue = result.error.issues.find(
        (i) => i.path[0] === "supervisory_notification_date",
      );
      expect(issue?.message).toBe(PATCH_DATE_REQUIRED_MSG);
    }
  });

  it("rejects supervisory_authority_notified=true with an empty string date", () => {
    const result = patchSchema.safeParse({
      supervisory_authority_notified: true,
      supervisory_notification_date: "",
    });
    expect(result.success).toBe(false);
    if (!result.success) {
      const issue = result.error.issues.find(
        (i) => i.path[0] === "supervisory_notification_date",
      );
      expect(issue?.message).toBe(PATCH_DATE_REQUIRED_MSG);
    }
  });

  it("rejects a future supervisory_notification_date", () => {
    const tomorrow = new Date();
    tomorrow.setDate(tomorrow.getDate() + 1);
    const result = patchSchema.safeParse({
      supervisory_authority_notified: true,
      supervisory_notification_date: isoDate(tomorrow),
    });
    expect(result.success).toBe(false);
    if (!result.success) {
      const issue = result.error.issues.find(
        (i) => i.path[0] === "supervisory_notification_date",
      );
      expect(issue?.message).toBe(PATCH_DATE_FUTURE_MSG);
    }
  });

  it("accepts today's date as supervisory_notification_date", () => {
    const today = isoDate(new Date());
    const result = patchSchema.safeParse({
      supervisory_authority_notified: true,
      supervisory_notification_date: today,
    });
    expect(result.success).toBe(true);
  });

  it("accepts an unset date when supervisory_authority_notified=false", () => {
    const result = patchSchema.safeParse({
      supervisory_authority_notified: false,
    });
    expect(result.success).toBe(true);
  });

  it("accepts an unset date when supervisory_authority_notified is omitted", () => {
    const result = patchSchema.safeParse({
      status: "IN_REVIEW",
      internal_note: "Triage in progress.",
    });
    expect(result.success).toBe(true);
  });

  it("rejects an internal_note longer than 2000 characters", () => {
    const result = patchSchema.safeParse({
      internal_note: "x".repeat(2001),
    });
    expect(result.success).toBe(false);
    if (!result.success) {
      const issue = result.error.issues.find(
        (i) => i.path[0] === "internal_note",
      );
      expect(issue).toBeDefined();
    }
  });
});
