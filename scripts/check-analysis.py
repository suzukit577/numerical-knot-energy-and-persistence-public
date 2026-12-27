#!/usr/bin/env python3
"""Test C++ output, Fukuhara-type descent and HomCloud analysis together."""

import hashlib
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

import matplotlib
import numpy as np
from PIL import Image

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "analysis"))

matplotlib.use("Agg")

from compute_pd import finite_off_diagonal_pairs
from energy_flow_animation import EnergyFlowAnimation
from energy_flow_config import EnergyFlowConfig
from inspect_multistart_stops import inspect_stops
from knot_geometry import segment_distance
from persistence_metrics import PersistenceMetrics

SAMPLER = PROJECT_ROOT / ".build/numerics/sample-circle"
ENERGY_FLOW = PROJECT_ROOT / ".build/numerics/knot-energy-flow"
NATIVE_BINARIES = (
    SAMPLER,
    ENERGY_FLOW,
    PROJECT_ROOT / ".build/numerics/knot-deformation",
    PROJECT_ROOT / ".build/numerics/knot-resample-polygon",
    PROJECT_ROOT / ".build/numerics/knot-shape-distance",
)
COMPUTE_PD = PROJECT_ROOT / "analysis/compute_pd.py"
RUN_DEFORMATION = PROJECT_ROOT / "analysis/run_knot_deformation.py"
RUN_ENERGY_FLOW = PROJECT_ROOT / "analysis/run_knot_energy_flow.py"
RUN_MULTISTART = PROJECT_ROOT / "analysis/run_multistart_experiment.py"
RUN_NUMERICAL_STUDY = PROJECT_ROOT / "analysis/run_numerical_study.py"
GENERATE_MULTISTART_REPORT = PROJECT_ROOT / "analysis/generate_multistart_report.py"
KNOTS = ("trefoil", "figure-eight")


def _run(command: list[str]) -> subprocess.CompletedProcess[str]:
    """Run a subprocess with data output separate from diagnostic logs."""
    completed = subprocess.run(command, check=False, capture_output=True, text=True)
    if completed.returncode != 0:
        # Retain captured stderr because CalledProcessError alone omits the details.
        detail = completed.stderr.strip() or completed.stdout.strip() or "no subprocess output"
        raise RuntimeError(f"command failed ({completed.returncode}): {detail}")
    return completed


def check_circle_reference(work: Path) -> None:
    """Use the known degree-one pair of three points on a circle to check radii and overwrite protection."""
    for index, radius in enumerate((1.0, 2.0)):
        points_path = work / f"circle-{index}.txt"
        with points_path.open("w", encoding="utf-8") as output:
            subprocess.run([str(SAMPLER), "3", str(radius)], check=True, text=True, stdout=output)
        points = np.loadtxt(points_path)
        np.testing.assert_allclose(np.linalg.norm(points, axis=1), radius, rtol=1e-13)

        result_dir = work / f"circle-{index}-h1"
        command = [sys.executable, str(COMPUTE_PD), str(points_path), str(result_dir)]
        _run(command)
        metadata = json.loads((result_dir / "metadata.json").read_text(encoding="utf-8"))
        if metadata["finite_pairs"] != 1 or metadata["essential_pairs"] != 0:
            raise AssertionError(f"Unexpected H1 diagram: {metadata}")
        pairs = np.loadtxt(result_dir / "pairs.csv", delimiter=",", skiprows=1, ndmin=2)
        expected = np.array([[radius * math.sin(math.pi / 3.0), radius]])
        np.testing.assert_allclose(pairs, expected, rtol=1e-10, atol=1e-12)

        # Check that an existing computation cannot be silently replaced.
        previous = {path.name: path.read_bytes() for path in result_dir.iterdir()}
        repeated = subprocess.run(command, check=False, capture_output=True, text=True)
        if (
            repeated.returncode == 0
            or {path.name: path.read_bytes() for path in result_dir.iterdir()} != previous
        ):
            raise AssertionError("Existing analysis results were overwritten.")

        if metadata["input_sha256"] != hashlib.sha256(points_path.read_bytes()).hexdigest():
            raise AssertionError("Recorded input hash does not match the analyzed input.")
        retry_dir = work / f"retry-{index}"
        subprocess.run(
            [sys.executable, str(COMPUTE_PD), str(points_path), str(retry_dir)],
            check=True,
            capture_output=True,
            text=True,
        )
        retry_pairs = np.loadtxt(retry_dir / "pairs.csv", delimiter=",", skiprows=1, ndmin=2)
        np.testing.assert_allclose(retry_pairs, pairs, rtol=1e-10, atol=1e-12)
        retry_metadata = json.loads((retry_dir / "metadata.json").read_text(encoding="utf-8"))
        if retry_metadata["input_sha256"] != metadata["input_sha256"]:
            raise AssertionError("Recomputed analysis has a different input identity.")


def _load_rows(path: Path) -> np.ndarray:
    """Return an iterable structured array even for one row."""
    return np.atleast_1d(
        np.genfromtxt(
            path,
            delimiter=",",
            names=True,
            dtype=None,
            encoding="utf-8",
        )
    )


def check_persistence_metric_edge_cases() -> None:
    """Test empty diagrams, zero lifetimes and reversed birth–death pairs."""
    pairs = np.array([[0.0, 0.0], [0.0, 2.0]])
    metrics = PersistenceMetrics.compute(pairs, pairs)
    if not math.isfinite(metrics.entropy) or metrics.normalized_entropy != 0.0:
        raise AssertionError("Persistence entropy mishandled a zero-lifetime pair.")
    if metrics.bottleneck_from_reference != 0.0:
        raise AssertionError("A persistence diagram is not at distance zero from itself.")
    balanced = PersistenceMetrics.compute(np.array([[0.0, 1.0], [2.0, 3.0]]), pairs)
    # Two equal lifetimes yield probabilities (1/2, 1/2) and maximum entropy log(2).
    np.testing.assert_allclose(balanced.entropy, np.log(2.0))
    np.testing.assert_allclose(balanced.normalized_entropy, 1.0)
    np.testing.assert_allclose(balanced.total_l2, np.sqrt(2.0))
    empty = np.empty((0, 2))
    nonempty = np.array([[1.0, 3.0], [4.0, 5.0]])
    empty_metrics = PersistenceMetrics.compute(nonempty, empty)
    # Bottleneck distance uses the maximum norm. The persim Wasserstein cost uses L2.
    np.testing.assert_allclose(empty_metrics.bottleneck_from_reference, 1.0)
    np.testing.assert_allclose(empty_metrics.wasserstein_from_reference, 3.0 / np.sqrt(2.0))
    try:
        PersistenceMetrics.compute(np.array([[2.0, 1.0]]), empty)
    except ValueError:
        pass
    else:
        raise AssertionError("A negative persistence lifetime was accepted.")


def check_diagonal_pair_policy() -> None:
    """Check that only diagonal pairs within a few ulps disappear on lattice inputs."""
    almost_diagonal = np.nextafter(0.5, 1.0)
    filtered, discarded = finite_off_diagonal_pairs(
        np.array([[0.5, 0.5], [0.5, almost_diagonal], [0.2, 0.4]])
    )
    np.testing.assert_allclose(filtered, np.array([[0.2, 0.4]]))
    if discarded != 2:
        raise AssertionError("Diagonal persistence pairs were not counted.")
    try:
        finite_off_diagonal_pairs(np.array([[0.4, 0.2]]))
    except ValueError:
        pass
    else:
        raise AssertionError("A materially negative persistence lifetime was accepted.")


def check_independent_segment_reference() -> None:
    """Test nearly parallel intersecting segments against a rational reference in Python."""
    for count, angle in ((32, 1e-8), (32, 1e-5), (512, 1e-2), (2_000, 1e-1)):
        length = 1.0 / count
        first_start = np.array([-0.5 * length, 0.0, 0.0])
        first_end = np.array([0.5 * length, 0.0, 0.0])
        second_direction = np.array([math.cos(angle), math.sin(angle), 0.0]) * length
        measured = segment_distance(
            first_start,
            first_end,
            -0.5 * second_direction,
            0.5 * second_direction,
        )
        if measured > 1e-12 * length:
            raise AssertionError(f"Near-parallel crossing was missed: {count=}, {angle=}")


def check_cli_validation_parity(work: Path) -> None:
    """Check common input bounds in both Python and C++."""
    try:
        EnergyFlowConfig(work / "invalid", 15, 2, 1, "scholtes", 2.0)
    except ValueError:
        pass
    else:
        raise AssertionError("Python accepted fewer than 16 curve vertices.")
    completed = subprocess.run(
        [
            str(ENERGY_FLOW),
            "curve",
            "trefoil",
            "15",
            "--frames",
            "2",
            "--steps-per-frame",
            "1",
            "--energy",
            "scholtes",
            "--exponent",
            "2",
        ],
        check=False,
        capture_output=True,
        text=True,
    )
    if completed.returncode == 0:
        raise AssertionError("C++ accepted fewer than 16 curve vertices.")


def check_native_build_info() -> None:
    """Check that every CLI exposes the same machine-readable build information."""
    required = {"compiler", "cplusplus", "standard_library", "build_flags", "eigen"}
    for binary in NATIVE_BINARIES:
        information = json.loads(_run([str(binary), "--build-info"]).stdout)
        if not required <= information.keys():
            raise AssertionError(f"Incomplete build information from {binary.name}.")
        if int(information["cplusplus"]) < 202002:
            raise AssertionError(f"Non-C++20 build reported by {binary.name}.")


def check_deformation_dataset(work: Path) -> None:
    """Check data layout and geometry under an invertible linear map."""
    output_dir = work / "deformation"
    _run(
        [
            sys.executable,
            str(RUN_DEFORMATION),
            str(output_dir),
            "--points",
            "24",
            "--frames",
            "3",
        ]
    )
    metadata = json.loads((output_dir / "results.json").read_text(encoding="utf-8"))
    if metadata["point_count"] != 24 or metadata["frame_count"] != 3:
        raise AssertionError("Unexpected deformation metadata.")
    for knot in KNOTS:
        summary = _load_rows(output_dir / knot / "summary.csv")
        trajectory = _load_rows(output_dir / knot / "trajectory.csv")
        if len(summary) != 3 or not (summary["ambient_determinant"] > 0.0).all():
            raise AssertionError(f"Invalid invertible deformation summary: {knot}")
        if not (summary["min_nonadjacent_edge_distance"] > 0.0).all():
            raise AssertionError(f"Self-intersection found in deformation frames: {knot}")
        frame_ids, counts = np.unique(trajectory["frame"], return_counts=True)
        if len(frame_ids) != 3 or not (counts == 24).all():
            raise AssertionError(f"Incomplete deformation trajectory: {knot}")
        np.testing.assert_allclose(summary["polygon_length"], 1.0, rtol=1e-12, atol=1e-12)


def check_energy_flow_dataset(work: Path) -> None:
    """Check Fukuhara-type descent and numerical clearance along the path."""
    output_dir = work / "energy-flow"
    _run(
        [
            sys.executable,
            str(RUN_ENERGY_FLOW),
            str(output_dir),
            "--points",
            "24",
            "--lattice",
            "trefoil",
            "--lattice",
            "figure-eight",
            "--frames",
            "3",
            "--steps-per-frame",
            "1",
            "--energy",
            "fukuhara",
            "--exponent",
            "3",
        ]
    )
    metadata = json.loads((output_dir / "results.json").read_text(encoding="utf-8"))
    if metadata["energy_model"] != "fukuhara":
        raise AssertionError("Energy model attribution is missing from metadata.")
    if [item["point_count"] for item in metadata["knots"]] != [34, 44]:
        raise AssertionError("The thesis lattice-knot vertex counts were not preserved.")
    for knot in KNOTS:
        summary = _load_rows(output_dir / knot / "summary.csv")
        if len(summary) != 3 or not (np.diff(summary["energy"]) <= 1e-9).all():
            raise AssertionError(f"Fukuhara-type energy increased: {knot}")
        for column in (
            "min_nonadjacent_edge_distance",
            "nonlocal_clearance",
            "transition_clearance_lower_bound",
            "initialization_clearance_lower_bound",
        ):
            if not (summary[column] > 0.0).all():
                raise AssertionError(f"Nonpositive safety margin in {column}: {knot}")
        if not (summary["nonlocal_clearance"] >= summary["min_nonadjacent_edge_distance"]).all():
            raise AssertionError(f"Nonlocal clearance is below the global clearance: {knot}")
        for column in (
            "energy_evaluations",
            "gradient_evaluations",
            "retraction_attempts",
            "retraction_newton_iterations",
            "guard_checks",
            "rejected_by_retraction",
            "rejected_by_guard",
            "rejected_by_energy",
        ):
            if (np.diff(summary[column]) < 0).any():
                raise AssertionError(f"Nonmonotone cumulative diagnostic in {column}: {knot}")
        if not (summary["max_edge_error"] < 1e-10).all():
            raise AssertionError(f"Equilateral constraint drifted: {knot}")
        np.testing.assert_allclose(summary["polygon_length"], 1.0, rtol=1e-10, atol=1e-10)
        for column in (
            "l2_persistence",
            "persistence_entropy",
            "normalized_persistence_entropy",
            "bottleneck_from_initial",
            "wasserstein_from_initial",
        ):
            if not np.isfinite(summary[column]).all():
                raise AssertionError(f"Nonfinite persistence metric in {column}: {knot}")
        np.testing.assert_allclose(summary["bottleneck_from_initial"][0], 0.0, atol=1e-12)

    check_flow_gif(output_dir / "trefoil", work)


def check_flow_gif(dataset: Path, work: Path) -> None:
    """Encode the three computed frames without ImageMath binary operations."""
    animation = EnergyFlowAnimation(
        trajectory=_load_rows(dataset / "trajectory.csv"),
        summaries=_load_rows(dataset / "summary.csv"),
        pairs=_load_rows(dataset / "pairs.csv"),
        display_name="Trefoil",
        energy_label="Fukuhara-type energy",
    )
    gif = work / "flow.gif"
    # Exercise the Pillow GIF encoder for CVE-2026-137940 and skip the separate MP4 encoder.
    with (
        patch("PIL._imagingmath.binop", side_effect=AssertionError) as binary,
        patch("imageio.v2.get_writer"),
    ):
        animation.write(gif, work / "flow.mp4")
        binary.assert_not_called()
    with Image.open(gif) as image:
        if image.n_frames != len(animation.summaries):
            raise AssertionError("The GIF does not contain one frame per summary row.")


def check_multistart_dataset(work: Path) -> None:
    """Test ambient-isotopic starting shapes and endpoint comparisons."""
    output_dir = work / "multistart"
    _run(
        [
            sys.executable,
            str(RUN_MULTISTART),
            str(output_dir),
            "--knot",
            "trefoil",
            "--points",
            "16",
            "--starts",
            "2",
            "--frames",
            "2",
            "--steps-per-frame",
            "1",
        ]
    )
    _run([sys.executable, str(GENERATE_MULTISTART_REPORT), str(output_dir)])

    metadata = json.loads((output_dir / "results.json").read_text(encoding="utf-8"))
    if metadata["energy_model"] != "scholtes" or metadata["knots"] != ["trefoil"]:
        raise AssertionError("Unexpected multi-start metadata.")
    stops = inspect_stops(output_dir)
    if len(stops) != 2 or any(
        row["iteration"] != 1 or row["reason"] != "maximum_iterations" for row in stops
    ):
        raise AssertionError("Unexpected termination after one iteration.")
    summary = output_dir / "energy-flow" / "trefoil-start-00" / "summary.csv"
    saved = summary.read_text(encoding="utf-8")
    # Removing the terminal frame must prevent a comparison with the initial state.
    summary.write_text("".join(saved.splitlines(keepends=True)[:2]), encoding="utf-8")
    try:
        inspect_stops(output_dir)
    except ValueError as error:
        if "replay differs from saved iteration" not in str(error):
            raise
    else:
        raise AssertionError("A truncated summary passed the replay check.")
    finally:
        summary.write_text(saved, encoding="utf-8")
    runs = _load_rows(output_dir / "runs.csv")
    knots = _load_rows(output_dir / "knot-summary.csv")
    if len(runs) != 2 or len(knots) != 1 or int(knots["start_count"][0]) != 2:
        raise AssertionError("Unexpected multi-start table dimensions.")
    if not (runs["final_energy"] <= runs["initial_energy"] + 1e-9).all():
        raise AssertionError("Scholtes energy increased in a multi-start run.")
    if not (runs["minimum_clearance"] > 0.0).all():
        raise AssertionError("A multi-start run lost its positive clearance.")
    if str(knots["knot"][0]) != "trefoil":
        raise AssertionError("The knot label was not preserved in the summary table.")
    for column in (
        "final_energy_relative_spread",
        "terminal_bottleneck_diameter",
        "terminal_wasserstein_diameter",
        "maximum_final_gradient_norm",
    ):
        if not math.isfinite(float(knots[column][0])) or float(knots[column][0]) < 0.0:
            raise AssertionError(f"Invalid multi-start aggregate in {column}.")
    if float(knots["minimum_transition_bound"][0]) <= 0.0:
        raise AssertionError("A multi-start transition lost its positive safety bound.")
    for filename in ("multistart-comparison.svg", "report.md"):
        if not (output_dir / filename).is_file():
            raise AssertionError(f"Missing multi-start report output: {filename}")
    if "Trefoil" not in (output_dir / "report.md").read_text(encoding="utf-8"):
        raise AssertionError("The multi-start report lost the display name.")


def check_numerical_study(work: Path) -> None:
    """Compare methods, fixed PH sample counts and shape distances on small inputs."""
    output_dir = work / "numerical-study"
    _run(
        [
            sys.executable,
            str(RUN_NUMERICAL_STUDY),
            str(output_dir),
            "--curve",
            "trefoil",
            "--points",
            "16",
            "--frames",
            "2",
            "--steps-per-frame",
            "1",
            "--ph-points",
            "16",
            "--shape-samples",
            "16",
        ]
    )
    study = _load_rows(output_dir / "study.csv")
    expected = {"gradient-descent", "conjugate-gradient", "simulated-annealing"}
    if len(study) != 3 or set(study["optimizer"]) != expected:
        raise AssertionError("The numerical study did not compare all primary optimizers.")
    if not (study["termination_reason"] == "maximum_iterations").all():
        raise AssertionError("Maximum-iteration termination was not recorded.")
    if not np.isfinite(study["shape_rms_to_reference"]).all():
        raise AssertionError("The numerical study produced a nonfinite shape distance.")
    for condition in (
        "gradient-descent-n16",
        "conjugate-gradient-n16",
        "simulated-annealing-n16",
    ):
        frame = np.loadtxt(output_dir / condition / "trefoil" / "frames" / "frame-001.txt", ndmin=2)
        if frame.shape != (16, 3):
            raise AssertionError("The requested PH point count was not preserved.")


def main() -> None:
    """Run small integration tests in a temporary directory."""
    scratch = PROJECT_ROOT / ".build/analysis-check"
    scratch.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=scratch) as temp:
        work = Path(temp)
        check_diagonal_pair_policy()
        check_persistence_metric_edge_cases()
        check_independent_segment_reference()
        check_cli_validation_parity(work)
        check_native_build_info()
        check_circle_reference(work)
        check_deformation_dataset(work)
        check_energy_flow_dataset(work)
        check_multistart_dataset(work)
        check_numerical_study(work)
    print(
        "Checked the reference circle, linear deformation, Fukuhara-type descent, multiple starts, "
        "resolution, optimizers and degree-one PH at each frame."
    )


if __name__ == "__main__":
    main()
