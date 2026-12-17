// Match the Python ViewResponse contract.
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

/** Keep tiny nonzero values distinct from zero and missing JSON entries. */
export function cellText(value: unknown): string {
  if (value === null || value === undefined) return "—";
  if (typeof value === "number")
    return Number.isInteger(value) ? String(value) : value.toPrecision(10);
  return String(value);
}
