// 小さい PH 値と欠損の表示が区別されることを検査する
import { expect, test } from "vitest";
import { cellText } from "./types";
test("短寿命点を表示上のゼロへ丸めない", () => {
  expect(Number(cellText(1e-12))).toBe(1e-12);
  expect(cellText(0)).toBe("0");
  expect(cellText(null)).toBe("—");
});
