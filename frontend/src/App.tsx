// 画面選択、API の非同期状態、意味を持つ HTML 表示を所有する
import { useEffect, useRef, useState } from "react";
import { Chart } from "./Chart";
import {
  cellText,
  type Block,
  type Catalog,
  type Control,
  type View,
} from "./types";

async function getJson<T>(url: string, signal: AbortSignal): Promise<T> {
  const response = await fetch(url, { signal });
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    throw new Error(
      typeof body.detail === "string"
        ? body.detail
        : `読込に失敗しました (${response.status})`,
    );
  }
  return response.json() as Promise<T>;
}

/** 数表の値を HTML として解釈せず、見出しと列見出しを付ける */
function Blocks({ blocks }: { blocks: Block[] }) {
  return (
    <div className="blocks">
      {blocks.map((block, index) => {
        switch (block.kind) {
          case "heading":
            return <h2 key={index}>{block.text}</h2>;
          case "text":
            return <p key={index}>{block.text}</p>;
          case "notice":
            return (
              <p key={index} className={`notice ${block.tone}`}>
                {block.text}
              </p>
            );
          case "metric":
            return (
              <dl className="metric" key={index}>
                <dt>{block.text}</dt>
                <dd>{block.value}</dd>
                {block.delta && <dd>変化 {block.delta}</dd>}
              </dl>
            );
          case "figure":
            return block.figure && <Chart key={index} figure={block.figure} />;
          case "details":
            return (
              <details key={index}>
                <summary>{block.text}</summary>
                <Blocks blocks={block.children} />
              </details>
            );
          case "table":
            return (
              <div key={index} className="table-scroll">
                <table>
                  <caption>{block.text || "保存済み数値データ"}</caption>
                  <thead>
                    <tr>
                      {block.columns.map((column) => (
                        <th key={column} scope="col">
                          {column}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {block.rows.map((row, rowIndex) => (
                      <tr key={rowIndex}>
                        {row.map((value, columnIndex) => (
                          <td key={columnIndex}>{cellText(value)}</td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            );
        }
      })}
    </div>
  );
}

/** 関連する選択肢は明示的な更新操作で送信し、操作途中に画面を移さない */
function Controls({
  controls,
  onSubmit,
  busy,
}: {
  controls: Control[];
  onSubmit: (values: Record<string, string>) => void;
  busy: boolean;
}) {
  const [draft, setDraft] = useState<Record<string, string>>({});
  useEffect(
    () =>
      setDraft(
        Object.fromEntries(
          controls.map((control) => [control.key, control.value]),
        ),
      ),
    [controls],
  );
  if (!controls.length) return null;
  return (
    <form
      className="controls"
      action="/"
      method="get"
      aria-label="表示条件"
      onSubmit={(event) => {
        event.preventDefault();
        onSubmit(draft);
      }}
    >
      {controls.map((control, index) => {
        const id = `control-${index}`;
        return (
          <div className="field" key={control.key}>
            <label htmlFor={id}>{control.label}</label>
            {control.kind === "select" ? (
              <select
                id={id}
                name={control.key}
                value={draft[control.key] ?? control.value}
                onChange={(event) => {
                  // 結び目変更で PH 軌跡の候補が変わるため、後続条件を送信から外す
                  const next = Object.fromEntries(
                    controls
                      .slice(0, index + 1)
                      .map((item) => [item.key, draft[item.key] ?? item.value]),
                  );
                  next[control.key] = event.target.value;
                  setDraft(next);
                }}
              >
                {control.options.map((option) => (
                  <option key={option.value} value={option.value}>
                    {option.label}
                  </option>
                ))}
              </select>
            ) : (
              <>
                <input
                  id={id}
                  name={control.key}
                  type="range"
                  min={control.minimum ?? 0}
                  max={control.maximum ?? 1}
                  // 既定閾値が刻み幅の格子に乗らなくても、ブラウザー側で丸めない
                  step="any"
                  value={draft[control.key] ?? control.value}
                  aria-valuetext={draft[control.key] ?? control.value}
                  onChange={(event) =>
                    setDraft({ ...draft, [control.key]: event.target.value })
                  }
                />
                <output htmlFor={id}>
                  {draft[control.key] ?? control.value}
                </output>
              </>
            )}
          </div>
        );
      })}
      <button type="submit" disabled={busy}>
        表示を更新
      </button>
    </form>
  );
}

export function App() {
  const [catalog, setCatalog] = useState<Catalog>();
  const [viewId, setViewId] = useState("");
  const [selection, setSelection] = useState<Record<string, string>>({});
  const [view, setView] = useState<View>();
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [retry, setRetry] = useState(0);
  const heading = useRef<HTMLHeadingElement>(null);
  useEffect(() => {
    const controller = new AbortController();
    void getJson<Catalog>("/api/catalog", controller.signal)
      .then((result) => {
        if (controller.signal.aborted) return;
        setCatalog(result);
        // 初回だけ既定画面を選び、再試行では画面と選択条件を維持する
        setViewId(
          (current) =>
            current ||
            result.views.find((item) => item.available)?.id ||
            result.views[0]?.id ||
            "",
        );
      })
      .catch((error) => {
        if (!controller.signal.aborted) setError(String(error.message));
      });
    return () => controller.abort();
  }, [retry]);
  useEffect(() => {
    if (!viewId) return;
    const controller = new AbortController();
    setBusy(true);
    setError("");
    setView(undefined);
    void getJson<View>(
      `/api/views/${encodeURIComponent(viewId)}?${new URLSearchParams(selection)}`,
      controller.signal,
    )
      .then((result) => {
        if (controller.signal.aborted) return;
        setView(result);
        document.title = `${result.title} | 結び目 PH`;
        heading.current?.focus();
      })
      .catch((error) => {
        if (!controller.signal.aborted) setError(String(error.message));
      })
      .finally(() => {
        if (!controller.signal.aborted) setBusy(false);
      });
    return () => controller.abort();
  }, [viewId, selection, retry]);
  return (
    <>
      <a className="skip" href="#content">
        本文へ移動
      </a>
      <header>
        <p className="eyebrow">LOCAL RESEARCH VIEWER</p>
        <h1>結び目とパーシステンス</h1>
        <p>保存した数値実験を、形状・指標・生成消滅対から確認する。</p>
      </header>
      <nav aria-label="実験の画面">
        {catalog?.views.map((item) => (
          <button
            type="button"
            aria-pressed={viewId === item.id}
            key={item.id}
            onClick={() => {
              setViewId(item.id);
              setSelection({});
            }}
          >
            {item.title}
            {!item.available && "（データ未設定）"}
          </button>
        ))}
      </nav>
      <main id="content">
        <h2 ref={heading} tabIndex={-1}>
          {view?.title ?? "実験データ"}
        </h2>
        {busy && <progress aria-label="実験データを読み込み中" />}
        {error && (
          <div role="alert">
            <p>{error}</p>
            <button
              type="button"
              onClick={() => setRetry((value) => value + 1)}
            >
              再読込
            </button>
          </div>
        )}
        {view && (
          <>
            <Controls
              controls={view.controls}
              onSubmit={setSelection}
              busy={busy}
            />
            <Blocks blocks={view.blocks} />
          </>
        )}
      </main>
      <footer>
        保存済みデータの読み取り専用表示。数値検査の結果と数学的な保証を区別してください。
      </footer>
    </>
  );
}
