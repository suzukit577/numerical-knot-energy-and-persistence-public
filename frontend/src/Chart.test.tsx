// @vitest-environment jsdom
// Check resize notifications during a view change without starting WebGL.
import { act } from "react";
import { createRoot } from "react-dom/client";
import { expect, test, vi } from "vitest";
import Plotly from "plotly.js-dist-min";
import { Chart } from "./Chart";

vi.mock("plotly.js-dist-min", () => ({
  default: {
    newPlot: vi.fn().mockResolvedValue(undefined),
    purge: vi.fn(),
    Plots: { resize: vi.fn() },
  },
}));

test("resizes visible plots and skips zero-size or detached plots", async () => {
  let notify: (width: number, height: number) => void;
  vi.stubGlobal("IS_REACT_ACT_ENVIRONMENT", true);
  vi.stubGlobal(
    "ResizeObserver",
    class {
      constructor(callback: (entries: { contentRect: { width: number; height: number } }[]) => void) {
        notify = (width, height) => callback([{ contentRect: { width, height } }]);
      }
      observe() {}
      disconnect() {}
    },
  );
  const container = document.createElement("div");
  document.body.append(container);
  const root = createRoot(container);
  try {
    await act(async () => root.render(<Chart figure={{ data: [], layout: {} }} />));
    notify!(0, 360);
    notify!(640, 0);
    expect(Plotly.Plots.resize).not.toHaveBeenCalled();
    notify!(640, 360);
    expect(Plotly.Plots.resize).toHaveBeenCalledWith(container.querySelector(".plot"));
    container.remove();
    notify!(640, 360);
    expect(Plotly.Plots.resize).toHaveBeenCalledTimes(1);
  } finally {
    await act(async () => root.unmount());
    container.remove();
    vi.unstubAllGlobals();
  }
});
