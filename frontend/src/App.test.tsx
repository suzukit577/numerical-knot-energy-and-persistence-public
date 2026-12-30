// @vitest-environment jsdom
// Exercise the retry path in the DOM and check that it retains the view and its filters.
import { act } from "react";
import { createRoot, type Root } from "react-dom/client";
import { afterEach, beforeEach, expect, test, vi } from "vitest";
import { LanguageProvider } from "./LanguageButton";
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
  if (!result) throw new Error(`Button not found: ${text}`);
  return result;
}

test("Retains the selected view and filter through language changes and retries", async () => {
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
              { id: "first", title: "First view", available: true },
              { id: "second", title: "Second view", available: true },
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
        throw new Error("Temporary connection error");
      }
      const second = input.includes("second");
      return {
        ok: true,
        json: async () => ({
          version: 1,
          title: second ? "Second view" : "First view",
          blocks: [],
          controls: second
            ? [
                {
                  key: "choice",
                  label: "Value to display",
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
  await act(async () =>
    root.render(
      <LanguageProvider>
        <App />
      </LanguageProvider>,
    ),
  );
  await act(async () => button("Second view").click());
  const select = container.querySelector("select")!;
  await act(async () => {
    select.value = "b";
    select.dispatchEvent(new Event("change", { bubbles: true }));
  });
  const beforeSwitch = requests.length;
  await act(async () => button("日本語").click());
  expect(document.documentElement.lang).toBe("ja");
  expect(button("表示を更新")).toBeTruthy();
  expect(container.querySelector("select")?.value).toBe("b");
  await act(async () => button("English").click());
  expect(document.documentElement.lang).toBe("en");
  expect(requests).toHaveLength(beforeSwitch);
  await act(async () => button("Update view").click());
  expect(container.querySelector('[role="alert"]')?.textContent).toContain(
    "Temporary connection error",
  );
  const countBeforeRetry = requests.length;
  await act(async () => button("Retry").click());
  expect(container.querySelector("main > h2")?.textContent).toBe("Second view");
  expect(container.querySelector("select")?.value).toBe("b");
  expect(
    requests
      .slice(countBeforeRetry)
      .filter((url) => url.startsWith("/api/views/")),
  ).toEqual(["/api/views/second?choice=b"]);
  expect(container.querySelector('[role="alert"]')).toBeNull();
});
