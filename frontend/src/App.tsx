import { useText } from "./language";
import { LanguageButton } from "./LanguageButton";
// Manage view selection, pending requests and semantic markup.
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
        : `Could not load the view (${response.status})`,
    );
  }
  return response.json() as Promise<T>;
}

/** Render table entries as text with a caption and column headers. */
function Blocks({ blocks }: { blocks: Block[] }) {
  const t = useText();
  return (
    <div className="blocks">
      {blocks.map((block, index) => {
        switch (block.kind) {
          case "heading":
            return <h2 key={index}>{t(block.text)}</h2>;
          case "text":
            return <p key={index}>{t(block.text)}</p>;
          case "notice":
            return (
              <p key={index} className={`notice ${block.tone}`}>
                {t(block.text)}
              </p>
            );
          case "metric":
            return (
              <dl className="metric" key={index}>
                <dt>{t(block.text)}</dt>
                <dd>{block.value}</dd>
                {block.delta && (
                  <dd>
                    {t("Change")} {block.delta}
                  </dd>
                )}
              </dl>
            );
          case "figure":
            return block.figure && <Chart key={index} figure={block.figure} />;
          case "details":
            return (
              <details key={index}>
                <summary>{t(block.text)}</summary>
                <Blocks blocks={block.children} />
              </details>
            );
          case "table":
            return (
              <div key={index} className="table-scroll">
                <table>
                  <caption>{t(block.text || "Saved measurements")}</caption>
                  <thead>
                    <tr>
                      {block.columns.map((column) => (
                        <th key={column} scope="col">
                          {t(column)}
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

/** Submit related filters together to avoid switching views mid-selection. */
function Controls({
  controls,
  onSubmit,
  busy,
}: {
  controls: Control[];
  onSubmit: (values: Record<string, string>) => void;
  busy: boolean;
}) {
  const t = useText();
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
      aria-label={t("View settings")}
      onSubmit={(event) => {
        event.preventDefault();
        onSubmit(draft);
      }}
    >
      {controls.map((control, index) => {
        const id = `control-${index}`;
        return (
          <div className="field" key={control.key}>
            <label htmlFor={id}>{t(control.label)}</label>
            {control.kind === "select" ? (
              <select
                id={id}
                name={control.key}
                value={draft[control.key] ?? control.value}
                onChange={(event) => {
                  // The knot determines the available PH tracks. Discard dependent selections.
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
                    {t(option.label)}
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
                  // Avoid rounding an initial threshold that falls between step values.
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
        {t("Update view")}
      </button>
    </form>
  );
}

export function App() {
  const t = useText();
  const [catalog, setCatalog] = useState<Catalog>();
  const [viewId, setViewId] = useState("");
  const [selection, setSelection] = useState<Record<string, string>>({});
  const [view, setView] = useState<View>();
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [retry, setRetry] = useState(0);
  useEffect(() => {
    document.title = view
      ? `${t(view.title)} | ${t("Knot energy and persistence")}`
      : t("Knot energy and persistence");
  }, [view, t]);
  const heading = useRef<HTMLHeadingElement>(null);
  useEffect(() => {
    const controller = new AbortController();
    void getJson<Catalog>("/api/catalog", controller.signal)
      .then((result) => {
        if (controller.signal.aborted) return;
        setCatalog(result);
        // Choose the default only once. Keep the current view and filters on retry.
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
        {t("Skip to content")}
      </a>
      <header>
        <LanguageButton />
        <p className="eyebrow">{t("LOCAL RESEARCH VIEWER")}</p>
        <h1>{t("Knot energy and persistence")}</h1>
        <p>{t("Compare saved shapes, measurements and birth–death pairs.")}</p>
      </header>
      <nav aria-label={t("Experiments")}>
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
            {t(item.title)}
            {!item.available && t(" (no data)")}
          </button>
        ))}
      </nav>
      <main id="content">
        <h2 ref={heading} tabIndex={-1}>
          {t(view?.title ?? "Experiment data")}
        </h2>
        {busy && <progress aria-label={t("Loading experiment data")} />}
        {error && (
          <div role="alert">
            <p>{t(error)}</p>
            <button
              type="button"
              onClick={() => setRetry((value) => value + 1)}
            >
              {t("Retry")}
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
        {t(
          "This view reads saved data only. Numerical checks cannot prove that knot type is preserved.",
        )}
      </footer>
    </>
  );
}
