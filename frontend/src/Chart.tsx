// Manage Plotly figures and keyboard-accessible frame selection.
import { useEffect, useId, useRef, useState } from "react";
import Plotly from "plotly.js-dist-min";
import type { Figure } from "./types";

/** Switch between frames supplied by the server without recomputing them. */
export function Chart({ figure }: { figure: Figure }) {
  const element = useRef<HTMLDivElement>(null);
  const id = useId();
  const [ready, setReady] = useState(false);
  const [error, setError] = useState("");
  const [frame, setFrame] = useState(0);
  const [playing, setPlaying] = useState(false);
  const frames = figure.frames ?? [];
  useEffect(() => {
    const target = element.current!;
    let active = true;
    setReady(false);
    setError("");
    setFrame(0);
    setPlaying(false);
    // Replace Plotly’s pointer slider with a native range input.
    const layout = {
      ...figure.layout,
      autosize: true,
      sliders: [],
      updatemenus: [],
    };
    delete layout.width;
    void Plotly.newPlot(target, figure.data, layout, {
      responsive: true,
      displaylogo: false,
      scrollZoom: false,
    })
      .then(async () => {
        if (!active) return;
        if (frames.length) await Plotly.addFrames(target, frames);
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
  }, [figure]);
  useEffect(() => {
    if (!ready || !frames.length || !element.current) return;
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
    (typeof title === "object" ? title.text : "Experiment plot") ?? "Experiment plot";
  return (
    <figure className="chart-card">
      <figcaption>{caption.replace(/<br\s*\/?\s*>/gi, " / ")}</figcaption>
      {error && <p role="alert">{error}</p>}
      <div
        className="plot-scroll"
        role="region"
        aria-label="Plot area (scroll horizontally)"
        tabIndex={0}
      >
        <div className="plot" ref={element} />
      </div>
      {frames.length > 1 && (
        <div className="frame-controls">
          <label htmlFor={id}>
            Saved frame <output>{frames[frame]?.name ?? frame}</output>
          </label>
          <input
            id={id}
            type="range"
            min={0}
            max={frames.length - 1}
            step={1}
            value={frame}
            disabled={!ready}
            aria-valuetext={`Saved frame ${frames[frame]?.name ?? frame}`}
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
            {playing ? "Pause" : "Play"}
          </button>
        </div>
      )}
    </figure>
  );
}
