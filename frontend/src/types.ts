// Python の ViewResponse に対応する、HTTP 表示モデルの契約
import type { Data, Frame, Layout } from "plotly.js";
export type Figure = {
  data: Data[];
  layout: Partial<Layout>;
  frames?: Frame[];
};
export type Control = {
  key: string;
  label: string;
  kind: "select" | "range";
  value: string;
  options: { value: string; label: string }[];
  minimum: number | null;
  maximum: number | null;
  step: number | null;
};
export type Block = {
  kind:
    "heading" | "text" | "notice" | "metric" | "figure" | "table" | "details";
  text: string;
  tone: "info" | "success" | "warning";
  value: string;
  delta: string | null;
  figure: Figure | null;
  columns: string[];
  rows: unknown[][];
  children: Block[];
};
export type View = {
  version: 1;
  title: string;
  controls: Control[];
  blocks: Block[];
};
export type Catalog = {
  views: { id: string; title: string; available: boolean }[];
};

/** 小さい非零値を表示上のゼロへ丸めず、JSON の欠損と区別する */
export function cellText(value: unknown): string {
  if (value === null || value === undefined) return "—";
  if (typeof value === "number")
    return Number.isInteger(value) ? String(value) : value.toPrecision(10);
  return String(value);
}
