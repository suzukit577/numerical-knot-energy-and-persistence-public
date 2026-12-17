#!/usr/bin/env python3
"""Compare final shapes and PH across vertex counts and constrained optimizers.

EnergyFlowRunner handles individual runs and PH. This module enumerates parameter
combinations, compares final shapes and saves the study table.
"""

import argparse
import csv
import json
import subprocess
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from energy_flow_config import EnergyFlowConfig
from initial_shape import BUILT_IN_CURVES, InitialShape
from result_tables import write_rows
from run_knot_energy_flow import EnergyFlowRunner

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SHAPE_DISTANCE = PROJECT_ROOT / ".build/numerics/knot-shape-distance"


@dataclass
class StudyRun:
    """Pair a summary row with the vertices needed for later shape comparisons."""

    row: dict
    terminal_points: Path


class NumericalStudy:
    """Run the shared solver across resolutions and optimizers."""

    def __init__(
        self,
        output_dir: Path,
        curve: str,
        point_counts: tuple[int, ...],
        optimizers: tuple[str, ...],
        frames: int,
        steps_per_frame: int,
        gradient_tolerance: float,
        fixed_step_size: float,
        random_seed: int,
        initial_temperature: float,
        cooling_rate: float,
        minimum_temperature: float,
        annealing_displacement_fraction: float,
        ph_points: int,
        shape_samples: int,
    ) -> None:
        self.output_dir = output_dir.resolve()
        self.curve = curve
        self.point_counts = point_counts
        self.optimizers = optimizers
        self.frames = frames
        self.steps_per_frame = steps_per_frame
        self.gradient_tolerance = gradient_tolerance
        self.fixed_step_size = fixed_step_size
        self.random_seed = random_seed
        self.initial_temperature = initial_temperature
        self.cooling_rate = cooling_rate
        self.minimum_temperature = minimum_temperature
        self.annealing_displacement_fraction = annealing_displacement_fraction
        self.ph_points = ph_points
        self.shape_samples = shape_samples

    def run(self) -> None:
        """Create a directory per condition and measure distances from a common reference."""
        self.output_dir.mkdir(parents=True, exist_ok=False)
        # Cross vertex counts with methods so both factors can vary independently.
        runs = [
            self._run_condition(point_count, optimizer)
            for point_count in self.point_counts
            for optimizer in self.optimizers
        ]
        # Prefer the finest steepest descent run, falling back to the last condition.
        reference = max(
            (run for run in runs if run.row["optimizer"] == "gradient-descent"),
            key=lambda run: run.row["point_count"],
            default=runs[-1],
        )
        for run in runs:
            # Use the same reference shape for all comparisons.
            run.row["shape_rms_to_reference"] = self._shape_distance(
                run.terminal_points, reference.terminal_points
            )
            run.row["shape_reference"] = reference.row["condition"]
        write_rows(self.output_dir / "study.csv", [run.row for run in runs])
        metadata = {
            "experiment": "vertex-count and constrained-optimizer comparison",
            "curve": self.curve,
            "point_counts": list(self.point_counts),
            "optimizers": list(self.optimizers),
            "maximum_iterations": (self.frames - 1) * self.steps_per_frame,
            "gradient_tolerance": self.gradient_tolerance,
            "fixed_step_size": self.fixed_step_size,
            "random_seed": self.random_seed,
            "initial_temperature": self.initial_temperature,
            "cooling_rate": self.cooling_rate,
            "minimum_temperature": self.minimum_temperature,
            "annealing_displacement_fraction": self.annealing_displacement_fraction,
            "persistence_point_count": self.ph_points,
            "shape_distance_samples": self.shape_samples,
            "shape_reference": reference.row["condition"],
            "scope": (
                "Finite numerical runs with monitored polygonal isotopy; not a convergence "
                "proof or a knot classifier."
            ),
        }
        (self.output_dir / "results.json").write_text(
            json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )

    def _run_condition(self, point_count: int, optimizer: str) -> StudyRun:
        """Run a single combination of vertex count and optimizer."""
        condition = f"{optimizer}-n{point_count}"
        condition_dir = self.output_dir / condition
        # Name each option so adding settings cannot shift positional arguments.
        config = EnergyFlowConfig(
            output_dir=condition_dir,
            point_count=point_count,
            frame_count=self.frames,
            steps_per_frame=self.steps_per_frame,
            energy_model="scholtes",
            exponent=2.0,
            gradient_tolerance=self.gradient_tolerance,
            persistence_point_count=self.ph_points,
            optimizer=optimizer,
            fixed_step_size=self.fixed_step_size,
            random_seed=self.random_seed,
            initial_temperature=self.initial_temperature,
            cooling_rate=self.cooling_rate,
            minimum_temperature=self.minimum_temperature,
            annealing_displacement_fraction=self.annealing_displacement_fraction,
        )
        EnergyFlowRunner(config, (InitialShape.built_in(self.curve),)).run()
        run_dir = condition_dir / self.curve
        summary = np.atleast_1d(
            np.genfromtxt(run_dir / "summary.csv", delimiter=",", names=True, dtype=None)
        )
        trajectory = np.atleast_1d(
            np.genfromtxt(run_dir / "trajectory.csv", delimiter=",", names=True, dtype=None)
        )
        final_frame = int(np.max(trajectory["frame"]))
        terminal = trajectory[trajectory["frame"] == final_frame]
        terminal_path = run_dir / "terminal-points.txt"
        # Save plain vertices for the native shape-distance CLI and manual inspection.
        np.savetxt(
            terminal_path,
            np.column_stack((terminal["x"], terminal["y"], terminal["z"])),
            fmt="%.17g",
        )
        result = json.loads((condition_dir / "results.json").read_text(encoding="utf-8"))["knots"][
            0
        ]
        last = summary[-1]
        return StudyRun(
            {
                "condition": condition,
                "point_count": point_count,
                "optimizer": optimizer,
                "termination_reason": result["termination_reason"],
                "converged": int(result["converged"]),
                "iterations": int(result["iterations"]),
                "accepted_steps": int(result["accepted_steps"]),
                "acceptance_rate": float(result["acceptance_rate"]),
                # Record evaluation counts for the main kernels as well as iteration counts.
                "energy_evaluations": int(result["energy_evaluations"]),
                "gradient_evaluations": int(result["gradient_evaluations"]),
                "retraction_attempts": int(result["retraction_attempts"]),
                "retraction_newton_iterations": int(result["retraction_newton_iterations"]),
                "guard_checks": int(result["guard_checks"]),
                "elapsed_seconds": float(result["elapsed_seconds"]),
                "rejected_by_retraction": int(result["rejected_by_retraction"]),
                "rejected_by_guard": int(result["rejected_by_guard"]),
                "rejected_by_energy": int(result["rejected_by_energy"]),
                "initial_energy": float(summary["energy"][0]),
                "final_energy": float(last["energy"]),
                "final_gradient_norm": float(last["gradient_norm"]),
                "final_temperature": float(last["temperature"]),
                "minimum_clearance": float(np.min(summary["min_nonadjacent_edge_distance"])),
                "minimum_nonlocal_clearance": float(np.min(summary["nonlocal_clearance"])),
                "final_max_persistence": float(last["max_persistence"]),
                "final_total_persistence": float(last["total_persistence"]),
                "final_bottleneck_from_initial": float(last["bottleneck_from_initial"]),
            },
            terminal_path,
        )

    def _shape_distance(self, first: Path, second: Path) -> float:
        """Compare terminal shapes at different resolutions under the same native conventions."""
        # Keep Procrustes alignment in one C++ implementation.
        completed = subprocess.run(
            [str(SHAPE_DISTANCE), str(first), str(second), str(self.shape_samples)],
            check=False,
            capture_output=True,
            text=True,
        )
        if completed.returncode != 0:
            detail = completed.stderr.strip() or "no subprocess output"
            raise ValueError(f"shape-distance computation failed: {detail}")
        return float(next(csv.DictReader(completed.stdout.splitlines()))["rms_distance"])


def main() -> None:
    """Validate study conditions and start the finite comparison."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output_dir", type=Path)
    parser.add_argument("--curve", choices=BUILT_IN_CURVES, default="trefoil")
    parser.add_argument("--points", action="append", type=int, dest="point_counts")
    parser.add_argument(
        "--optimizer",
        action="append",
        choices=(
            "gradient-descent",
            "fixed-step",
            "conjugate-gradient",
            "simulated-annealing",
        ),
        dest="optimizers",
    )
    parser.add_argument("--frames", type=int, default=5)
    parser.add_argument("--steps-per-frame", type=int, default=4)
    parser.add_argument("--gradient-tolerance", type=float, default=1e-8)
    parser.add_argument("--fixed-step-size", type=float, default=1e-5)
    parser.add_argument("--random-seed", type=int, default=20241009)
    parser.add_argument("--initial-temperature", type=float, default=1.0)
    parser.add_argument("--cooling-rate", type=float, default=0.995)
    parser.add_argument("--minimum-temperature", type=float, default=1e-8)
    parser.add_argument("--annealing-displacement-fraction", type=float, default=0.02)
    parser.add_argument("--ph-points", type=int, default=48)
    parser.add_argument("--shape-samples", type=int, default=64)
    args = parser.parse_args()
    point_counts = tuple(args.point_counts or (24, 32, 48))
    # Allow fixed steps for regression comparisons. The default study uses three methods.
    optimizers = tuple(
        args.optimizers or ("gradient-descent", "conjugate-gradient", "simulated-annealing")
    )
    if len(point_counts) != len(set(point_counts)) or len(optimizers) != len(set(optimizers)):
        parser.error("point counts and optimizers must be unique")
    try:
        NumericalStudy(
            args.output_dir,
            args.curve,
            point_counts,
            optimizers,
            args.frames,
            args.steps_per_frame,
            args.gradient_tolerance,
            args.fixed_step_size,
            args.random_seed,
            args.initial_temperature,
            args.cooling_rate,
            args.minimum_temperature,
            args.annealing_displacement_fraction,
            args.ph_points,
            args.shape_samples,
        ).run()
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"run_numerical_study: {error}\n")
    print(args.output_dir.resolve())


if __name__ == "__main__":
    main()
