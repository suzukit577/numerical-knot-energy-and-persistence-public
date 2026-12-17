// Distinguish small persistence values from missing entries.
import { expect, test } from "vitest";
import { cellText } from "./types";
test("Preserves nonzero values for short-lived features", () => {
  expect(Number(cellText(1e-12))).toBe(1e-12);
  expect(cellText(0)).toBe("0");
  expect(cellText(null)).toBe("—");
});
