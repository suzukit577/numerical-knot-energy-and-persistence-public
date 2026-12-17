#!/usr/bin/env python3
"""Generate comparison plots, video and reports for GitHub from the bundled runs.

Read saved files without starting new numerical experiments or PH computations.
"""

import argparse
import json
import os
import re
import tomllib
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
os.environ.setdefault("MPLCONFIGDIR", str(PROJECT_ROOT / ".cache/matplotlib"))

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from energy_flow_animation import EnergyFlowAnimation
from generate_multistart_report import comparison_figure as multistart_comparison_figure

LABELS = {
    "trefoil": "Trefoil",
    "figure-eight": "Figure-eight",
    "cinquefoil": "Cinquefoil",
}
COLORS = {"scholtes": "#7c3aed", "fukuhara": "#2563eb"}


def load_rows(path: Path) -> np.ndarray:
    """Return an iterable structured array even when the CSV has only one row."""
    return np.atleast_1d(
        np.genfromtxt(
            path,
            delimiter=",",
            names=True,
            dtype=None,
            encoding="utf-8",
        )
    )


def load_dataset(root: Path) -> tuple[dict, dict[str, np.ndarray]]:
    """Load summaries only for experiments listed in the manifest."""
    metadata = json.loads((root / "results.json").read_text(encoding="utf-8"))
    summaries = {
        entry["knot"]: load_rows(root / entry["knot"] / "summary.csv")
        for entry in metadata["knots"]
    }
    return metadata, summaries


def save_svg(figure: plt.Figure, output: Path) -> None:
    """Normalize Matplotlib SVG output for version control."""
    # Keep IDs and timestamps stable across identical runs.
    with matplotlib.rc_context({"svg.hashsalt": "numerical-knot-energy-and-persistence"}):
        figure.savefig(
            output,
            format="svg",
            bbox_inches="tight",
            metadata={"Date": None},
        )
    # Some Matplotlib versions emit trailing whitespace. Normalize it at generation
    # time so formatters leave the resulting figure unchanged.
    normalized = "\n".join(
        line.rstrip() for line in output.read_text(encoding="utf-8").splitlines()
    )
    output.write_text(normalized + "\n", encoding="utf-8")


def comparison_figure(datasets: list[tuple[dict, dict[str, np.ndarray]]], output: Path) -> None:
    """Compare relative energy and distance from each initial diagram on aligned axes."""
    labels = list(LABELS)
    figure, axes = plt.subplots(2, len(labels), figsize=(12, 6), sharex=True)
    for column, label in enumerate(labels):
        for metadata, summaries in datasets:
            summary = summaries[label]
            model = metadata["energy_model"]
            axes[0, column].plot(
                summary["accepted_step"],
                summary["energy"] / summary["energy"][0],
                marker="o",
                color=COLORS[model],
                # Use labels supported by the bundled fonts for reproducible SVG output.
                label=model.capitalize(),
            )
            axes[1, column].plot(
                summary["accepted_step"],
                summary["bottleneck_from_initial"],
                marker="o",
                color=COLORS[model],
            )
        axes[0, column].set_title(LABELS[label])
        axes[0, column].grid(alpha=0.25)
        axes[1, column].grid(alpha=0.25)
        axes[1, column].set_xlabel("accepted step")
    axes[0, 0].set_ylabel("energy / initial energy")
    axes[1, 0].set_ylabel("bottleneck distance from initial PD")
    axes[0, 0].legend(frameon=False)
    figure.suptitle("Knot-energy descent and persistence-diagram displacement")
    figure.tight_layout()
    save_svg(figure, output)
    plt.close(figure)


def multistart_rows_markdown(knot_rows: np.ndarray, labels: dict[str, str]) -> str:
    """Format the endpoint diagnostics once per knot."""
    rows = []
    for row in knot_rows:
        knot = str(row["knot"])
        rows.append(
            f"| {labels.get(knot, knot)} | "
            f"{100.0 * float(row['initial_energy_relative_spread']):.3f}% | "
            f"{float(row['final_energy_minimum']):.6g}–"
            f"{float(row['final_energy_maximum']):.6g} | "
            f"{100.0 * float(row['final_energy_relative_spread']):.3f}% | "
            f"{float(row['terminal_bottleneck_diameter']):.6g} | "
            f"{float(row['maximum_final_gradient_norm']):.6g} | "
            f"{float(row['minimum_transition_bound']):.6g} |"
        )
    return "\n".join(rows)


def readme_comparison(summaries: dict[str, np.ndarray], text: dict) -> str:
    """Compare Scholtes energy decreases with endpoint bottleneck distances."""
    rows = [text["comparison_header"], "| --- | ---: | ---: |"]
    for knot in LABELS:
        summary = summaries[knot]
        energy = summary["energy"]
        decrease = 100.0 * (1.0 - energy[-1] / energy[0])
        distance = summary["bottleneck_from_initial"][-1]
        rows.append(f"| {text['knots'][knot]} | {decrease:.2f}% | {distance:.5f} |")
    return "\n".join(rows)


def readme_multistart_section(knot_rows: np.ndarray, run_rows: np.ndarray, template: str) -> str:
    """Summarize endpoint spread and the closest nonlocal approach for the figure-eight."""
    summaries = {str(row["knot"]): row for row in knot_rows}
    figure_eight = summaries["figure-eight"]
    closest_run = min(
        (row for row in run_rows if str(row["knot"]) == "figure-eight"),
        key=lambda row: float(row["minimum_nonlocal_clearance"]),
    )
    return template.format(
        count=int(figure_eight["start_count"]),
        spread=100.0 * float(figure_eight["final_energy_relative_spread"]),
        label=closest_run["label"],
        clearance=float(closest_run["minimum_nonlocal_clearance"]),
        edge_i=int(closest_run["final_clearance_edge_i"]),
        edge_j=int(closest_run["final_clearance_edge_j"]),
        gap=int(closest_run["final_clearance_index_separation"]),
    )


def replace_generated_section(document: str, name: str, content: str) -> str:
    """Replace exactly one named block and leave the surrounding prose intact."""
    start = f"<!-- generated:{name}:start -->"
    end = f"<!-- generated:{name}:end -->"
    pattern = re.compile(rf"{re.escape(start)}.*?{re.escape(end)}", re.DOTALL)
    replacement = f"{start}\n{content}\n{end}"
    updated, count = pattern.subn(lambda _: replacement, document)
    if count != 1:
        raise ValueError(f"expected one generated section: {name}")
    return updated


def report_markdown(
    datasets: list[tuple[dict, dict[str, np.ndarray]]],
    multistart_metadata: dict,
    multistart_rows: np.ndarray,
    animation_metadata: dict,
    animation_summary: np.ndarray,
    text: dict,
) -> str:
    """Use the same measurements and formatting for both language editions."""
    rows = []
    animation_result = animation_metadata["knots"][0]
    termination = animation_result["termination_reason"]
    termination_description = text["termination"].get(termination, termination)
    animation_energy = text["energy"].get(
        animation_metadata["energy_model"], animation_metadata["energy_model"]
    )
    exponents = {metadata["energy_model"]: metadata["exponent"] for metadata, _ in datasets}
    for metadata, summaries in datasets:
        for label in LABELS:
            summary = summaries[label]
            change = 100.0 * (summary["energy"][-1] / summary["energy"][0] - 1.0)
            rows.append(
                f"| {text['energy'][metadata['energy_model']]} | {text['knots'][label]} | "
                f"{change:.2f}% | "
                f"{summary['bottleneck_from_initial'][-1]:.5f} | "
                f"{summary['normalized_persistence_entropy'][-1]:.3f} | "
                f"{np.min(summary['transition_clearance_lower_bound']):.5f} |"
            )
    point_counts = {metadata["point_count"] for metadata, _ in datasets}
    frame_limits = {metadata["frame_count_limit"] for metadata, _ in datasets}
    step_counts = {metadata["steps_per_frame"] for metadata, _ in datasets}
    condition = text["mixed"]
    if len(point_counts) == len(frame_limits) == len(step_counts) == 1:
        condition = text["condition"].format(
            n=next(iter(point_counts)),
            frames=next(iter(frame_limits)),
            steps=next(iter(step_counts)),
        )
    lower, upper = multistart_metadata["deformation_parameter_range"]
    return text["report"].format(
        vertices=animation_result["point_count"],
        model=animation_energy,
        exponent=animation_metadata["exponent"],
        initial=animation_summary["energy"][0],
        final=animation_summary["energy"][-1],
        limit=animation_metadata["maximum_iterations"],
        trials=animation_result["iterations"],
        accepted=animation_result["accepted_steps"],
        reason=termination_description,
        g0=animation_summary["gradient_norm"][0],
        g1=animation_summary["gradient_norm"][-1],
        tolerance=animation_metadata["gradient_tolerance"],
        energy_rows="\n".join(rows),
        condition=condition,
        scholtes=exponents["scholtes"],
        fukuhara=exponents["fukuhara"],
        start_rows=multistart_rows_markdown(multistart_rows, text["knots"]),
        n=multistart_metadata["point_count"],
        frames=multistart_metadata["frame_count"],
        steps=multistart_metadata["steps_per_frame"],
        lo=lower,
        hi=upper,
        count=multistart_metadata["start_count_per_knot"],
    )


def main() -> None:
    """Regenerate both reports, README summaries and shared figures from the same runs."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scholtes", type=Path, default=Path("examples/scholtes-flow"))
    parser.add_argument("--fukuhara", type=Path, default=Path("examples/fukuhara-flow"))
    parser.add_argument("--multistart", type=Path, default=Path("examples/multistart"))
    parser.add_argument("--animation", type=Path, default=Path("examples/lattice-flow"))
    parser.add_argument("--output-docs", type=Path, default=PROJECT_ROOT / "docs")
    parser.add_argument("--readme", type=Path, default=PROJECT_ROOT / "README.md")
    parser.add_argument("--skip-video", action="store_true")
    args = parser.parse_args()
    scholtes = load_dataset(args.scholtes)
    datasets = [scholtes, load_dataset(args.fukuhara)]
    multistart_metadata = json.loads((args.multistart / "results.json").read_text(encoding="utf-8"))
    multistart_rows = load_rows(args.multistart / "knot-summary.csv")
    multistart_run_rows = load_rows(args.multistart / "runs.csv")
    animation_metadata, animation_summaries = load_dataset(args.animation)
    animation_label = animation_metadata["knots"][0]["knot"]
    animation = EnergyFlowAnimation(
        trajectory=load_rows(args.animation / animation_label / "trajectory.csv"),
        summaries=animation_summaries[animation_label],
        pairs=load_rows(args.animation / animation_label / "pairs.csv"),
        display_name="Trefoil lattice polygon",
        energy_label=(
            f"{animation_metadata['energy_model']}-type energy "
            f"(a={animation_metadata['exponent']:g})"
        ),
    )
    assets = args.output_docs / "assets"
    assets.mkdir(parents=True, exist_ok=True)
    comparison_figure(datasets, assets / "energy-ph-comparison.svg")
    multistart_comparison_figure(
        args.multistart,
        multistart_metadata,
        assets / "multistart-comparison.svg",
    )
    if not args.skip_video:
        animation.write(assets / "energy-ph-evolution.gif", assets / "energy-ph-evolution.mp4")
    for language in (Path("."), Path("ja")):
        source = PROJECT_ROOT / "docs" / language
        target = args.output_docs / language
        target.mkdir(parents=True, exist_ok=True)
        with (source / "report.toml").open("rb") as file:
            text = tomllib.load(file)
        report = report_markdown(
            datasets,
            multistart_metadata,
            multistart_rows,
            animation_metadata,
            animation_summaries[animation_label],
            text,
        )
        readme = args.readme if language == Path(".") else target / "README.md"
        original = readme
        if language == Path("ja") and not readme.exists():
            original = source / "README.md"
        summary = readme_multistart_section(multistart_rows, multistart_run_rows, text["summary"])
        updated = replace_generated_section(
            original.read_text(encoding="utf-8"), "comparison", readme_comparison(scholtes[1], text)
        )
        updated = replace_generated_section(updated, "multistart", summary)
        (target / "numerical-results.md").write_text(report, encoding="utf-8")
        readme.write_text(updated, encoding="utf-8")


if __name__ == "__main__":
    main()
