#!/bin/sh
# Render TikZ sources as SVG files GitHub can display.
set -eu

tectonic_bin=${TECTONIC:-tectonic}
pdftocairo_bin=${PDFTOCAIRO:-pdftocairo}
build_dir=.build/docs-figures

# Keep intermediates out of docs/assets and publish only the finished SVG there.
mkdir -p "$build_dir"
"$tectonic_bin" docs/figures/data-flow.tex --outdir "$build_dir"
"$pdftocairo_bin" -svg "$build_dir/data-flow.pdf" docs/assets/data-flow.svg
