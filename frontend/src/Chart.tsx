// Plotly の lifecycle とキーボード操作可能なフレーム選択を所有する
import { useEffect, useId, useRef, useState } from "react";
import Plotly from "plotly.js-dist-min";
import type { Figure } from "./types";

/** サーバーが返した既存図を描画し、フレームを再計算せず切り替える */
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
    // Plotly のポインター用スライダーは native control へ置き換える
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
        if (active) setError("図を表示できません。再読み込みしてください。");
      });
    const observer = new ResizeObserver(() => {
      if (active) void Plotly.Plots.resize(target);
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
    // 遷移補間は研究上の数値軌道ではないため、保存フレームを即座に表示する
    void Plotly.animate(element.current, [frames[frame].name!], {
      mode: "immediate",
      frame: { duration: 0, redraw: true },
      transition: { duration: 0 },
    }).catch(() => setError("フレームを表示できません。"));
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
    (typeof title === "object" ? title.text : "数値実験の図") ?? "数値実験の図";
  return (
    <figure className="chart-card">
      <figcaption>{caption.replace(/<br\s*\/?\s*>/gi, " ／ ")}</figcaption>
      {error && <p role="alert">{error}</p>}
      <div
        className="plot-scroll"
        role="region"
        aria-label="図の表示領域（横スクロール可能）"
        tabIndex={0}
      >
        <div className="plot" ref={element} />
      </div>
      {frames.length > 1 && (
        <div className="frame-controls">
          <label htmlFor={id}>
            保存フレーム <output>{frames[frame]?.name ?? frame}</output>
          </label>
          <input
            id={id}
            type="range"
            min={0}
            max={frames.length - 1}
            step={1}
            value={frame}
            disabled={!ready}
            aria-valuetext={`保存フレーム ${frames[frame]?.name ?? frame}`}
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
            {playing ? "停止" : "再生"}
          </button>
        </div>
      )}
    </figure>
  );
}
