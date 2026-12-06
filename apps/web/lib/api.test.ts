import { expect, test } from "vitest";
import { isFinished } from "./api";
test("polling stops for every terminal backend status", () => {
  for (const status of ["COMPLETED", "FAILED", "PARTIAL"]) expect(isFinished(status)).toBe(true);
  for (const status of ["QUEUED", "VERIFYING"]) expect(isFinished(status)).toBe(false);
});
