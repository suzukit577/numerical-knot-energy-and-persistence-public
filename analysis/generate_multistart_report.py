#!/usr/bin/env python3
"""Plot and summarize energy and persistence across multiple starting shapes.

Read saved CSV and JSON files without rerunning the solver or HomCloud.
"""

import argparse
import json
import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
os.environ.setdefault("MPLCONFIGDIR", str(PROJECT_ROOT / ".cache/matplotlib"))

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt

DISPLAY_NAMES = {
    "unknot": "Unknot",
    "trefoil": "Trefoil",
    "figure-eight": "Figure-eight",
    "cinquefoil": "Cinquefoil",
    "septfoil": "Septfoil",
    "torus-3-4": "T(3,4)",
}


def load_rows(path: Path) -> np.ndarray:
    """Read CSV into an iterable structured array even for a single row."""
    # Infer each column type to accommodate knot names and numerical measurements together.
    return np.atleast_1d(
        np.genfromtxt(
            path,
            delimiter=",",
            names=True,
            dtype=None,
            encoding="utf-8",
        )
    )


def save_svg(figure: plt.Figure, output: Path) -> None:
    """Normalize SVG line endings for reproducible output in the same environment."""
    # Fix IDs and timestamps so identical inputs produce stable SVG diffs.
    with matplotlib.rc_context({"svg.hashsalt": "numerical-knot-energy-and-persistence"}):
        figure.savefig(
            output,
            format="svg",
            bbox_inches="tight",
            metadata={"Date": None},
        )
    normalized = "\n".join(
        line.rstrip() for line in output.read_text(encoding="utf-8").splitlines()
    )
    output.write_text(normalized + "\n", encoding="utf-8")


def comparison_figure(root: Path, metadata: dict, output: Path) -> None:
    """Overlay normalized energies and PH distances for each knot across starting shapes."""
    knots = metadata["knots"]
    start_count = metadata["start_count_per_knot"]
    figure, axes = plt.subplots(3, len(knots), figsize=(4.2 * len(knots), 8.2), squeeze=False)
    colors = plt.get_cmap("viridis")(np.linspace(0.12, 0.88, start_count))
    for column, knot in enumerate(knots):
        knot_starts = [start for start in metadata["starts"] if start["knot"] == knot]
        for start in knot_starts:
            summary = load_rows(root / "energy-flow" / start["label"] / "summary.csv")
            index = int(start["start_index"])
            legend = f"start {index + 1}, p={float(start['deformation_parameter']):.2f}"
            axes[0, column].plot(
                summary["accepted_step"],
                summary["energy"] / summary["energy"][0],
                marker="o",
                color=colors[index],
                label=legend,
            )
            axes[1, column].plot(
                summary["accepted_step"],
                summary["bottleneck_from_initial"],
                marker="o",
                color=colors[index],
            )
            axes[2, column].semilogy(
                summary["accepted_step"],
                summary["transition_clearance_lower_bound"],
                marker="o",
                color=colors[index],
            )
        axes[0, column].set_title(DISPLAY_NAMES.get(knot, knot))
        for row in range(3):
            axes[row, column].grid(alpha=0.25)
        axes[2, column].set_xlabel("accepted step")
    axes[0, 0].set_ylabel("energy / initial energy")
    axes[1, 0].set_ylabel("bottleneck distance from each initial PD")
    axes[2, 0].set_ylabel("transition clearance lower bound")
    axes[0, 0].legend(frameon=False, fontsize=8)
    figure.suptitle("Scholtes energy descent from reversibly deformed starts")
    figure.tight_layout()
    save_svg(figure, output)
    plt.close(figure)


def report_markdown(metadata: dict, knot_rows: np.ndarray) -> str:
    """Summarize endpoint variation and limits of interpretation for GitHub."""
    rows = []
    for row in knot_rows:
        rows.append(
            f"| {DISPLAY_NAMES.get(str(row['knot']), str(row['knot']))} | "
            f"{int(row['start_count'])} | "
            f"{float(row['final_energy_minimum']):.6g}–"
            f"{float(row['final_energy_maximum']):.6g} | "
            f"{100.0 * float(row['final_energy_relative_spread']):.3f}% | "
            f"{float(row['terminal_bottleneck_diameter']):.6g} | "
            f"{float(row['maximum_final_gradient_norm']):.6g} | "
            f"{float(row['minimum_transition_bound']):.6g} |"
        )
    return (
        """# Scholtes energy across starting shapes

We applied several linear maps with positive determinant to the same parametric curve, normalized the length and ran descent on Scholtes’ discrete Möbius energy from each starting shape. Each update checked the equal-edge constraint and a sufficient condition for avoiding crossings based on nonadjacent edge distances.

![Multi-start comparison](multistart-comparison.svg)

| Knot | Starts | Final energy range | Relative spread | Final diagram diameter | Largest final gradient norm | Smallest path bound |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
"""
        + "\n".join(rows)
        + f"""

Each run used {metadata["point_count"]} vertices, {metadata["frame_count"]} frames and up to {metadata["steps_per_frame"]} update attempts between saved frames. The diameter is the maximum bottleneck distance between final diagrams for the same knot.

These finite runs in double precision cannot establish convergence to local minima, distinct final shapes, the number of limiting states or general trends by knot type. A large final gradient or a small clearance bound makes energy alone particularly hard to interpret. See [starting shapes](starts.csv), [individual runs](runs.csv) and [summaries by knot](knot-summary.csv).
"""
    )


def main() -> None:
    """Read a multistart run and write a static report in the same directory."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("experiment_dir", type=Path)
    args = parser.parse_args()
    root = args.experiment_dir.resolve()
    metadata = json.loads((root / "results.json").read_text(encoding="utf-8"))
    knot_rows = load_rows(root / "knot-summary.csv")
    comparison_figure(root, metadata, root / "multistart-comparison.svg")
    (root / "report.md").write_text(report_markdown(metadata, knot_rows), encoding="utf-8")
    print(root / "report.md")


if __name__ == "__main__":
    main()
