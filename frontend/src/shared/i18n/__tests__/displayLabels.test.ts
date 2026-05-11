/**
 * Tests for the shared admin-display enum dictionary.
 *
 * The table-driven part asserts that EVERY canonical enum value (as
 * declared in `ENUM_VALUE_ARRAYS`) has a non-empty label in the
 * matching dictionary. If a backend ever ships a new enum value and
 * the dictionary isn't updated, this test fails CI and the admin
 * console keeps rendering the raw value (per the documented fallback).
 *
 * The fallback / warning tests exercise `formatEnum` and `formatEnumList`
 * for null/undefined input, unknown values, and the once-per-session
 * warn memo.
 */
import { afterEach, describe, expect, it, vi } from "vitest";

import {
  BREACH_CAUSE_LABELS,
  BREACH_TYPE_LABELS,
  DATA_CATEGORY_LABELS,
  DETECTION_SOURCE_LABELS,
  ENUM_VALUE_ARRAYS,
  formatEnum,
  formatEnumList,
  PERSON_CATEGORY_LABELS,
  POTENTIAL_CONSEQUENCE_LABELS,
  REPORTER_ROLE_LABELS,
  REPORT_TYPE_LABELS,
  resetEnumLabelWarningsForTests,
} from "../displayLabels";

interface DictUnderTest {
  readonly name: string;
  readonly dict: Record<string, string>;
  readonly values: ReadonlyArray<string>;
}

const DICTS: ReadonlyArray<DictUnderTest> = [
  { name: "REPORT_TYPE", dict: REPORT_TYPE_LABELS, values: ENUM_VALUE_ARRAYS.REPORT_TYPE },
  { name: "REPORTER_ROLE", dict: REPORTER_ROLE_LABELS, values: ENUM_VALUE_ARRAYS.REPORTER_ROLE },
  { name: "BREACH_TYPE", dict: BREACH_TYPE_LABELS, values: ENUM_VALUE_ARRAYS.BREACH_TYPE },
  { name: "BREACH_CAUSE", dict: BREACH_CAUSE_LABELS, values: ENUM_VALUE_ARRAYS.BREACH_CAUSE },
  {
    name: "DETECTION_SOURCE",
    dict: DETECTION_SOURCE_LABELS,
    values: ENUM_VALUE_ARRAYS.DETECTION_SOURCE,
  },
  {
    name: "PERSON_CATEGORY",
    dict: PERSON_CATEGORY_LABELS,
    values: ENUM_VALUE_ARRAYS.PERSON_CATEGORY,
  },
  { name: "DATA_CATEGORY", dict: DATA_CATEGORY_LABELS, values: ENUM_VALUE_ARRAYS.DATA_CATEGORY },
  {
    name: "POTENTIAL_CONSEQUENCE",
    dict: POTENTIAL_CONSEQUENCE_LABELS,
    values: ENUM_VALUE_ARRAYS.POTENTIAL_CONSEQUENCE,
  },
];

describe("displayLabels dictionaries", () => {
  for (const { name, dict, values } of DICTS) {
    describe(name, () => {
      for (const value of values) {
        it(`has a non-empty Polish label for "${value}"`, () => {
          const label = dict[value];
          expect(label, `${name}[${value}] should have a label`).toBeDefined();
          expect(label?.trim().length).toBeGreaterThan(0);
          // Polish labels do not contain the raw SCREAMING_SNAKE_CASE
          // identifier — verifies the label is a translation, not a copy
          // of the value.
          expect(label).not.toContain("_");
        });
      }

      it("contains exactly the canonical set of keys (no extras)", () => {
        const keys = Object.keys(dict).sort();
        const expected = [...values].sort();
        expect(keys).toEqual(expected);
      });
    });
  }
});

describe("formatEnum", () => {
  afterEach(() => {
    resetEnumLabelWarningsForTests();
    vi.restoreAllMocks();
  });

  it("returns the Polish label for a known value", () => {
    expect(formatEnum(BREACH_TYPE_LABELS, "CONFIDENTIALITY")).toBe(
      "Naruszenie poufności",
    );
  });

  it("returns null for null input", () => {
    expect(formatEnum(BREACH_TYPE_LABELS, null)).toBeNull();
  });

  it("returns null for undefined input", () => {
    expect(formatEnum(BREACH_TYPE_LABELS, undefined)).toBeNull();
  });

  it("returns the raw value and warns once for an unknown value", () => {
    const warn = vi.spyOn(console, "warn").mockImplementation(() => {});
    const out = formatEnum(BREACH_TYPE_LABELS, "MYSTERY_VALUE", "BREACH_TYPE");
    expect(out).toBe("MYSTERY_VALUE");
    expect(warn).toHaveBeenCalledTimes(1);
    expect(warn.mock.calls[0]?.[0]).toMatch(/MYSTERY_VALUE/);
    expect(warn.mock.calls[0]?.[0]).toMatch(/BREACH_TYPE/);
  });

  it("warns at most once per unknown value per session", () => {
    const warn = vi.spyOn(console, "warn").mockImplementation(() => {});
    formatEnum(BREACH_TYPE_LABELS, "MYSTERY_VALUE", "BREACH_TYPE");
    formatEnum(BREACH_TYPE_LABELS, "MYSTERY_VALUE", "BREACH_TYPE");
    formatEnum(BREACH_TYPE_LABELS, "MYSTERY_VALUE", "BREACH_TYPE");
    expect(warn).toHaveBeenCalledTimes(1);
  });

  it("warns again after resetEnumLabelWarningsForTests()", () => {
    const warn = vi.spyOn(console, "warn").mockImplementation(() => {});
    formatEnum(BREACH_TYPE_LABELS, "MYSTERY_VALUE", "BREACH_TYPE");
    resetEnumLabelWarningsForTests();
    formatEnum(BREACH_TYPE_LABELS, "MYSTERY_VALUE", "BREACH_TYPE");
    expect(warn).toHaveBeenCalledTimes(2);
  });

  it("warns separately for different unknown values", () => {
    const warn = vi.spyOn(console, "warn").mockImplementation(() => {});
    formatEnum(BREACH_TYPE_LABELS, "VALUE_A", "BREACH_TYPE");
    formatEnum(BREACH_TYPE_LABELS, "VALUE_B", "BREACH_TYPE");
    expect(warn).toHaveBeenCalledTimes(2);
  });
});

describe("formatEnumList", () => {
  afterEach(() => {
    resetEnumLabelWarningsForTests();
    vi.restoreAllMocks();
  });

  it("joins translated values with comma-space, preserving order", () => {
    expect(
      formatEnumList(BREACH_TYPE_LABELS, ["CONFIDENTIALITY", "AVAILABILITY"]),
    ).toBe("Naruszenie poufności, Naruszenie dostępności");
  });

  it("returns null for an empty array", () => {
    expect(formatEnumList(BREACH_TYPE_LABELS, [])).toBeNull();
  });

  it("returns null for null input", () => {
    expect(formatEnumList(BREACH_TYPE_LABELS, null)).toBeNull();
  });

  it("returns null for undefined input", () => {
    expect(formatEnumList(BREACH_TYPE_LABELS, undefined)).toBeNull();
  });

  it("falls back to raw values for unknown entries (still joined)", () => {
    vi.spyOn(console, "warn").mockImplementation(() => {});
    expect(
      formatEnumList(BREACH_TYPE_LABELS, ["CONFIDENTIALITY", "MYSTERY_X"]),
    ).toBe("Naruszenie poufności, MYSTERY_X");
  });
});
