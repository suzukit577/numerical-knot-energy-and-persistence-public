#!/usr/bin/env python3
"""Test additional energies, general torus knots, grid diagrams and external vertices."""

import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RUN_ENERGY_FLOW = PROJECT_ROOT / "analysis/run_knot_energy_flow.py"


def run(command: list[str]) -> None:
    """Retain subprocess diagnostics when a command fails."""
    completed = subprocess.run(command, check=False, capture_output=True, text=True)
    if completed.returncode != 0:
        detail = completed.stderr.strip() or completed.stdout.strip() or "no subprocess output"
        raise RuntimeError(f"command failed ({completed.returncode}): {detail}")


def rows(path: Path) -> np.ndarray:
    """Read a single-row CSV as an iterable structured array."""
    return np.atleast_1d(np.genfromtxt(path, delimiter=",", names=True))


def check_scholtes_torus_input(work: Path) -> None:
    """Independently verify Scholtes values, metadata and monotone descent."""
    output_dir = work / "scholtes-torus"
    run(
        [
            sys.executable,
            str(RUN_ENERGY_FLOW),
            str(output_dir),
            "--torus",
            "cinquefoil=2,5",
            "--points",
            "24",
            "--frames",
            "2",
            "--steps-per-frame",
            "1",
            "--energy",
            "scholtes",
            "--exponent",
            "2",
        ]
    )
    metadata = json.loads((output_dir / "results.json").read_text(encoding="utf-8"))
    if metadata["energy_model"] != "scholtes" or "Scholtes" not in metadata["energy_reference"]:
        raise AssertionError("Scholtes energy provenance is incomplete.")
    result = metadata["knots"][0]
    if result["input"] != {"kind": "torus-curve", "p": 2, "q": 5}:
        raise AssertionError("Torus-knot provenance is incomplete.")
    trajectory = rows(output_dir / "cinquefoil" / "trajectory.csv")
    for frame in np.unique(trajectory["frame"]):
        current = trajectory[trajectory["frame"] == frame]
        points = np.column_stack((current["x"], current["y"], current["z"]))
        edge_length = 1.0 / len(points)
        expected = 0.0
        for first in range(len(points)):
            for second in range(first + 1, len(points)):
                chord_squared = np.sum((points[first] - points[second]) ** 2)
                separation = second - first
                short_arc = min(separation, len(points) - separation)
                expected += 2.0 * edge_length**2 / chord_squared - 2.0 / short_arc**2
        np.testing.assert_allclose(current["energy"][0], expected, rtol=1e-11, atol=1e-12)
    summary = rows(output_dir / "cinquefoil" / "summary.csv")
    if not (np.diff(summary["energy"]) < 0.0).all():
        raise AssertionError("Scholtes energy did not decrease.")

    invalid_output = work / "invalid-scholtes"
    invalid = subprocess.run(
        [
            sys.executable,
            str(RUN_ENERGY_FLOW),
            str(invalid_output),
            "--curve",
            "unknot",
            "--energy",
            "scholtes",
            "--exponent",
            "3",
        ],
        check=False,
        capture_output=True,
        text=True,
    )
    if invalid.returncode == 0 or invalid_output.exists():
        raise AssertionError("Scholtes energy accepted an exponent other than 2.")


def check_external_input(work: Path) -> None:
    """Run an asymmetric external polygon through optimization and PH."""
    points_path = work / "custom-loop.txt"
    angles = 2.0 * np.pi * np.arange(24) / 24.0
    # Use a star-shaped projection to preserve embedding and asymmetric frequencies to avoid cospherical ties.
    radial = 2.0 + 0.17 * np.cos(3.0 * angles + 0.23) + 0.11 * np.sin(5.0 * angles + 0.41)
    points = np.column_stack(
        (
            radial * np.cos(angles),
            radial * np.sin(angles),
            0.31 * np.sin(2.0 * angles + 0.37) + 0.07 * np.cos(7.0 * angles + 0.13),
        )
    )
    np.savetxt(points_path, points, fmt="%.17g")
    output_dir = work / "external-energy-flow"
    run(
        [
            sys.executable,
            str(RUN_ENERGY_FLOW),
            str(output_dir),
            "--input",
            f"custom={points_path}",
            "--frames",
            "2",
            "--steps-per-frame",
            "1",
        ]
    )
    metadata = json.loads((output_dir / "results.json").read_text(encoding="utf-8"))
    result = metadata["knots"][0]
    if result["knot"] != "custom" or result["point_count"] != 24:
        raise AssertionError("External point input metadata is incomplete.")
    if result["input"] != {"kind": "point-file", "file": "input-points.txt"}:
        raise AssertionError("External point input provenance is incomplete.")
    if not (output_dir / "custom" / "input-points.txt").is_file():
        raise AssertionError("The exact external point input was not preserved.")


def check_lattice_alias(work: Path) -> None:
    """Verify that a subdivided lattice input retains the source shape and subdivision factor."""
    output_dir = work / "lattice-energy-flow"
    run(
        [
            sys.executable,
            str(RUN_ENERGY_FLOW),
            str(output_dir),
            "--lattice",
            "thesis-trefoil-n68=trefoil@2",
            "--frames",
            "2",
            "--steps-per-frame",
            "1",
        ]
    )
    metadata = json.loads((output_dir / "results.json").read_text(encoding="utf-8"))
    result = metadata["knots"][0]
    if result["point_count"] != 68 or result["input"] != {
        "kind": "built-in-lattice-knot",
        "name": "trefoil",
        "subdivision": 2,
    }:
        raise AssertionError("Lattice-knot provenance is incomplete.")


def check_stationary_unknot(work: Path) -> None:
    """Check stationarity, intrinsic PH and saved output for a planar unknot."""
    output_dir = work / "unknot-energy-flow"
    run(
        [
            sys.executable,
            str(RUN_ENERGY_FLOW),
            str(output_dir),
            "--curve",
            "unknot",
            "--points",
            "32",
            "--frames",
            "5",
            "--steps-per-frame",
            "1",
        ]
    )
    metadata = json.loads((output_dir / "results.json").read_text(encoding="utf-8"))
    result = metadata["knots"][0]
    if result["input"] != {"kind": "built-in-curve", "name": "unknot"}:
        raise AssertionError("Unknot provenance is incomplete.")
    summary = rows(output_dir / "unknot" / "summary.csv")
    if (
        metadata["frame_count_limit"] != 5
        or metadata["frame_count"] != 2
        or result["saved_frame_count"] != 2
        or result["termination_reason"] != "gradient_tolerance"
    ):
        raise AssertionError("Stationary input did not stop before the frame-count limit.")
    if not (summary["accepted_step"] == 0).all() or not np.allclose(
        summary["energy"], summary["energy"][0]
    ):
        raise AssertionError("The regular unknot should be recorded as stationary.")
    frame_metadata = json.loads(
        (output_dir / "unknot" / "frames/frame-000-h1/metadata.json").read_text(encoding="utf-8")
    )
    if frame_metadata["ambient_dimension"] != 3 or frame_metadata["intrinsic_dimension"] != 2:
        raise AssertionError("Planar unknot PH did not use its intrinsic dimension.")
    if frame_metadata["affine_projection"] != "orthonormal-affine-hull":
        raise AssertionError("Planar unknot PH provenance is incomplete.")


def check_grid_diagram(work: Path) -> None:
    """Run grid knot 6_2 from the published notation through optimization and PH."""
    output_dir = work / "grid-energy-flow"
    run(
        [
            sys.executable,
            str(RUN_ENERGY_FLOW),
            str(output_dir),
            "--grid",
            "six-two=6_2",
            "--frames",
            "2",
            "--steps-per-frame",
            "1",
        ]
    )
    metadata = json.loads((output_dir / "results.json").read_text(encoding="utf-8"))
    result = metadata["knots"][0]
    expected_input = {
        "kind": "grid-diagram",
        "name": "6_2",
        "subdivision": 1,
        "source": "https://pypi.org/project/database-knotinfo/2026.12.7/",
    }
    if result["point_count"] != 72 or result["input"] != expected_input:
        raise AssertionError("Grid-diagram provenance or vertex count is incomplete.")


def main() -> None:
    """Check additional inputs and energies in a temporary directory."""
    scratch = PROJECT_ROOT / ".build/energy-variant-check"
    scratch.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=scratch) as temp:
        work = Path(temp)
        check_scholtes_torus_input(work)
        check_external_input(work)
        check_lattice_alias(work)
        check_stationary_unknot(work)
        check_grid_diagram(work)
    print(
        "Checked Scholtes energy, torus knots, external vertices, the stationary unknot, lattice inputs and grid diagrams."
    )


if __name__ == "__main__":
    main()
