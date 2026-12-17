// @vitest-environment jsdom
// 失敗した画面の再試行で、画面と選択条件を失わないことを実際の DOM 操作から検査する
import { act } from "react";
import { createRoot, type Root } from "react-dom/client";
import { afterEach, beforeEach, expect, test, vi } from "vitest";
import { App } from "./App";

vi.mock("./Chart", () => ({ Chart: () => null }));
let root: Root;
let container: HTMLDivElement;

beforeEach(() => {
  vi.stubGlobal("IS_REACT_ACT_ENVIRONMENT", true);
  container = document.createElement("div");
  document.body.append(container);
  root = createRoot(container);
});
afterEach(async () => {
  await act(async () => root.unmount());
  container.remove();
  vi.unstubAllGlobals();
});

function button(text: string) {
  const result = Array.from(container.querySelectorAll("button")).find(
    (element) => element.textContent === text,
  );
  if (!result) throw new Error(`ボタンが見つかりません: ${text}`);
  return result;
}

test("別画面で条件を選択後に失敗しても、再読込は同じ画面と条件を再試行する", async () => {
  const requests: string[] = [];
  let failSelected = true;
  vi.stubGlobal(
    "fetch",
    vi.fn(async (input: string) => {
      requests.push(input);
      if (input === "/api/catalog") {
        return {
          ok: true,
          json: async () => ({
            views: [
              { id: "first", title: "最初の画面", available: true },
              { id: "second", title: "別の画面", available: true },
            ],
          }),
        };
      }
      if (
        input.includes("second") &&
        input.includes("choice=b") &&
        failSelected
      ) {
        failSelected = false;
        throw new Error("一時的な接続失敗");
      }
      const second = input.includes("second");
      return {
        ok: true,
        json: async () => ({
          version: 1,
          title: second ? "別の画面" : "最初の画面",
          blocks: [],
          controls: second
            ? [
                {
                  key: "choice",
                  label: "表示する値",
                  kind: "select",
                  value: input.includes("choice=b") ? "b" : "a",
                  options: [
                    { value: "a", label: "A" },
                    { value: "b", label: "B" },
                  ],
                },
              ]
            : [],
        }),
      };
    }),
  );
  await act(async () => root.render(<App />));
  await act(async () => button("別の画面").click());
  const select = container.querySelector("select")!;
  await act(async () => {
    select.value = "b";
    select.dispatchEvent(new Event("change", { bubbles: true }));
  });
  await act(async () => button("表示を更新").click());
  expect(container.querySelector('[role="alert"]')?.textContent).toContain(
    "一時的な接続失敗",
  );
  const countBeforeRetry = requests.length;
  await act(async () => button("再読込").click());
  expect(container.querySelector("main > h2")?.textContent).toBe("別の画面");
  expect(container.querySelector("select")?.value).toBe("b");
  expect(
    requests
      .slice(countBeforeRetry)
      .filter((url) => url.startsWith("/api/views/")),
  ).toEqual(["/api/views/second?choice=b"]);
  expect(container.querySelector('[role="alert"]')).toBeNull();
});
