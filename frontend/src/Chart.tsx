import { useText } from "./language";
// Manage Plotly figures and keyboard-accessible frame selection.
import { useEffect, useId, useRef, useState } from "react";
import Plotly from "plotly.js-dist-min";
import type { Figure } from "./types";

// The API returns JSON. Never translate coordinates, frame identifiers or arrays of observations.
function localizeLabels(node: unknown, translate: (s: string) => string) {
  if (!node || typeof node !== "object") return;
  for (const [key, value] of Object.entries(node)) {
    if (
      typeof value === "string" &&
      ["name", "text", "title", "hovertemplate"].includes(key)
    ) {
      (node as Record<string, unknown>)[key] = translate(value);
    } else if (
      !["x", "y", "z", "customdata", "color", "template"].includes(key)
    ) {
      localizeLabels(value, translate);
    }
  }
}

/** Switch between frames supplied by the server without recomputing them. */
export function Chart({ figure }: { figure: Figure }) {
  const t = useText();
  const element = useRef<HTMLDivElement>(null);
  const id = useId();
  const [ready, setReady] = useState(false);
  const [error, setError] = useState("");
  const [frame, setFrame] = useState(0);
  const [playing, setPlaying] = useState(false);
  const frames = figure.frames ?? [];
  useEffect(() => setFrame(0), [figure]);
  useEffect(() => {
    const target = element.current!;
    let active = true;
    setReady(false);
    setError("");

    setPlaying(false);
    // Replace Plotly’s pointer slider with a native range input.
    // Plotly mutates its inputs. Preserve the English labels for switching back.
    const copy = structuredClone(figure);
    localizeLabels(copy, t);
    const layout = {
      ...copy.layout,
      autosize: true,
      sliders: [],
      updatemenus: [],
    };
    delete layout.width;
    void Plotly.newPlot(target, copy.data, layout, {
      responsive: true,
      displaylogo: false,
      scrollZoom: false,
    })
      .then(async () => {
        if (!active) return;
        if (copy.frames?.length) await Plotly.addFrames(target, copy.frames);
        if (active) setReady(true);
      })
      .catch(() => {
        if (active) setError("Could not display the plot. Reload the page.");
      });
    const observer = new ResizeObserver(([entry]) => {
      // A view change can remove the plot before React runs the effect cleanup.
      if (!active || !target.isConnected) return;
      const { width, height } = entry.contentRect;
      if (width > 0 && height > 0) void Plotly.Plots.resize(target);
    });
    observer.observe(target);
    return () => {
      active = false;
      observer.disconnect();
      Plotly.purge(target);
    };
  }, [figure, t]);
  useEffect(() => {
    if (!ready || !frames[frame] || !element.current) return;
    // Show each saved frame directly. Interpolated transitions would introduce uncomputed shapes.
    void Plotly.animate(element.current, [frames[frame].name!], {
      mode: "immediate",
      frame: { duration: 0, redraw: true },
      transition: { duration: 0 },
    }).catch(() => setError("Could not display this frame."));
  }, [frame, ready, figure]);
  useEffect(() => {
    if (!playing || !ready || frames.length < 2) return;
    const timer = window.setInterval(
      () => setFrame((value) => (value + 1) % frames.length),
      400,
    );
    return () => window.clearInterval(timer);
  }, [playing, ready, frames.length]);
  const title = frames[frame]?.layout?.title ?? figure.layout.title;
  const caption =
    (typeof title === "object" ? title.text : t("Experiment plot")) ??
    t("Experiment plot");
  return (
    <figure className="chart-card">
      <figcaption>{t(caption.replace(/<br\s*\/?\s*>/gi, " / "))}</figcaption>
      {error && <p role="alert">{t(error)}</p>}
      <div
        className="plot-scroll"
        role="region"
        aria-label={t("Plot area (scroll horizontally)")}
        tabIndex={0}
      >
        <div className="plot" ref={element} />
      </div>
      {frames.length > 1 && (
        <div className="frame-controls">
          <label htmlFor={id}>
            {t("Saved frame")} <output>{frames[frame]?.name ?? frame}</output>
          </label>
          <input
            id={id}
            type="range"
            min={0}
            max={frames.length - 1}
            step={1}
            value={frame}
            disabled={!ready}
            aria-valuetext={`${t("Saved frame")} ${frames[frame]?.name ?? frame}`}
            onChange={(event) => {
              setPlaying(false);
              setFrame(Number(event.target.value));
            }}
          />
          <button
            type="button"
            disabled={!ready}
            onClick={() => setPlaying((value) => !value)}
          >
            {playing ? t("Pause") : t("Play")}
          </button>
        </div>
      )}
    </figure>
  );
}
