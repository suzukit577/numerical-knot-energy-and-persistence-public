#!/bin/sh
# TikZ の正本から GitHub が直接表示できる SVG を生成する
set -eu

tectonic_bin=${TECTONIC:-tectonic}
pdftocairo_bin=${PDFTOCAIRO:-pdftocairo}
build_dir=.build/docs-figures

# 中間生成物を追跡対象から分離し、docs/assets には完成した SVG だけを置く
mkdir -p "$build_dir"
"$tectonic_bin" docs/figures/data-flow.tex --outdir "$build_dir"
"$pdftocairo_bin" -svg "$build_dir/data-flow.pdf" docs/assets/data-flow.svg
