"""Run C++ deformation, check geometry, compute PH and save one initial shape's results.

The caller selects inputs and manages shared metadata. Each run owns one directory.
"""

import subprocess
from io import StringIO
from pathlib import Path

import numpy as np
from energy_flow_config import TERMINATION_REASONS, EnergyFlowConfig
from frame_persistence import FramePersistence, FramePersistenceComputer
from initial_shape import InitialShape
from knot_geometry import clearance_witness
from persistence_metrics import PersistenceMetrics
from persistence_series import PersistenceSeriesAnalyzer
from result_tables import write_pair_rows, write_rows


class KnotEnergyFlowRun:
    """Compute, cross-check and store one named initial shape."""

    def __init__(
        self,
        config: EnergyFlowConfig,
        shape: InitialShape,
        persistence: FramePersistenceComputer,
        generator: Path,
        resampler: Path,
    ) -> None:
        self.config = config
        self.shape = shape
        self.persistence = persistence
        self.generator = generator
        self.resampler = resampler

    def run(self) -> dict:
        experiment_dir = self.config.resolved_output_dir / self.shape.label
        # Require a fresh directory so runs with the same name cannot mix.
        experiment_dir.mkdir()
        native_arguments, input_metadata = self.shape.native_arguments(
            experiment_dir, self.config.point_count
        )
        trajectory_path = experiment_dir / "trajectory.csv"
        with trajectory_path.open("w", encoding="utf-8") as output:
            # Supply every optional argument so changes to native defaults cannot alter saved experiments.
            subprocess.run(
                [
                    str(self.generator),
                    *native_arguments,
                    "--frames",
                    str(self.config.frame_count),
                    "--steps-per-frame",
                    str(self.config.steps_per_frame),
                    "--energy",
                    self.config.energy_model,
                    "--exponent",
                    str(self.config.exponent),
                    "--gradient-tolerance",
                    str(self.config.gradient_tolerance),
                    "--relative-gradient-tolerance",
                    str(self.config.relative_gradient_tolerance),
                    "--method",
                    self.config.optimizer,
                    "--fixed-step-size",
                    str(self.config.fixed_step_size),
                    "--seed",
                    str(self.config.random_seed),
                    "--initial-temperature",
                    str(self.config.initial_temperature),
                    "--initial-temperature-scale",
                    str(self.config.initial_temperature_scale),
                    "--cooling-rate",
                    str(self.config.cooling_rate),
                    "--minimum-temperature",
                    str(self.config.minimum_temperature),
                    "--annealing-displacement-fraction",
                    str(self.config.annealing_displacement_fraction),
                ],
                check=True,
                text=True,
                stdout=output,
            )
        trajectory = np.genfromtxt(trajectory_path, delimiter=",", names=True)
        # Take times and vertex order directly from the C++ trajectory.
        summary_rows: list[dict] = []
        pair_rows: list[dict] = []
        frames_dir = experiment_dir / "frames"
        frames_dir.mkdir()
        persistence_series = PersistenceSeriesAnalyzer(self.persistence, frames_dir)
        frame_ids = np.unique(trajectory["frame"]).astype(int)
        # Reject missing frames before pairing the time series with PH results.
        if not np.array_equal(frame_ids, np.arange(len(frame_ids))):
            raise ValueError(f"noncontiguous frames in {self.shape.label}")
        for frame in frame_ids:
            current = trajectory[trajectory["frame"] == frame]
            # All vertices in a frame share its number. Row order determines connectivity.
            points = np.column_stack((current["x"], current["y"], current["z"]))
            measured_witness = clearance_witness(points)
            reported_clearance = float(current["min_nonadjacent_edge_distance"][0])
            # Compare independent implementations to catch errors in the C++ geometry.
            if not np.isclose(
                measured_witness.distance, reported_clearance, rtol=1e-10, atol=1e-12
            ):
                raise ValueError(
                    f"C++ and Python clearance disagree in {self.shape.label} frame {frame}"
                )
            reported_edges = (
                int(current["min_clearance_edge_i"][0]),
                int(current["min_clearance_edge_j"][0]),
                int(current["min_clearance_index_separation"][0]),
            )
            measured_edges = (
                measured_witness.first_edge,
                measured_witness.second_edge,
                measured_witness.index_separation,
            )
            if reported_edges != measured_edges:
                raise ValueError(
                    f"C++ and Python clearance witnesses disagree in "
                    f"{self.shape.label} frame {frame}"
                )
            nonlocal_witness = clearance_witness(points, 3)
            if not np.isclose(
                nonlocal_witness.distance,
                float(current["nonlocal_clearance"][0]),
                rtol=1e-10,
                atol=1e-12,
            ):
                raise ValueError(
                    f"C++ and Python nonlocal clearance disagree in "
                    f"{self.shape.label} frame {frame}"
                )
            persistence_points = self._persistence_points(points)
            frame_analysis = persistence_series.analyze(
                frame, float(current["time"][0]), persistence_points
            )
            pair_rows.extend(frame_analysis.pair_rows)
            summary_rows.append(
                self._summary_row(
                    frame,
                    current,
                    measured_witness.distance,
                    frame_analysis.persistence,
                    frame_analysis.metrics,
                )
            )
        write_rows(experiment_dir / "summary.csv", summary_rows)
        write_pair_rows(experiment_dir / "pairs.csv", pair_rows)
        return self._result(trajectory, input_metadata, summary_rows)

    def _persistence_points(self, points: np.ndarray) -> np.ndarray:
        """Use C++ arclength resampling only when PH needs a fixed sample count."""
        if self.config.persistence_point_count is None:
            return points
        # C++ uses polygon connectivity to generate samples. Python passes them to PH.
        source = StringIO()
        np.savetxt(source, points, fmt="%.17g")
        completed = subprocess.run(
            [str(self.resampler), str(self.config.persistence_point_count)],
            input=source.getvalue(),
            check=False,
            capture_output=True,
            text=True,
        )
        if completed.returncode != 0:
            detail = completed.stderr.strip() or "no subprocess output"
            raise ValueError(f"persistence resampling failed: {detail}")
        sampled = np.loadtxt(StringIO(completed.stdout), ndmin=2)
        # Check the returned shape too, since a successful process could still omit rows.
        if sampled.shape != (self.config.persistence_point_count, 3):
            raise ValueError(f"unexpected persistence sample shape: {sampled.shape}")
        return sampled

    @staticmethod
    def _summary_row(
        frame: int,
        current: np.ndarray,
        clearance: float,
        persistence: FramePersistence,
        metrics: PersistenceMetrics,
    ) -> dict:
        """Collapse diagnostics repeated for each vertex to one row per frame."""
        lifetimes = persistence.lifetimes
        return {
            "frame": frame,
            "time": float(current["time"][0]),
            "iteration": int(current["iteration"][0]),
            "accepted_step": int(current["accepted_step"][0]),
            "termination_code": int(current["termination_code"][0]),
            "converged": int(current["converged"][0]),
            "energy": float(current["energy"][0]),
            "gradient_norm": float(current["gradient_norm"][0]),
            "polygon_length": float(current["polygon_length"][0]),
            "max_edge_error": float(current["max_edge_error"][0]),
            "min_nonadjacent_edge_distance": clearance,
            "transition_clearance_lower_bound": float(
                current["transition_clearance_lower_bound"][0]
            ),
            "max_vertex_displacement": float(current["max_vertex_displacement"][0]),
            "step_size": float(current["step_size"][0]),
            "initialization_clearance_lower_bound": float(
                current["initialization_clearance_lower_bound"][0]
            ),
            "temperature": float(current["temperature"][0]),
            "min_clearance_edge_i": int(current["min_clearance_edge_i"][0]),
            "min_clearance_edge_j": int(current["min_clearance_edge_j"][0]),
            "min_clearance_index_separation": int(current["min_clearance_index_separation"][0]),
            "nonlocal_clearance": float(current["nonlocal_clearance"][0]),
            "rejected_by_retraction": int(current["rejected_by_retraction"][0]),
            "rejected_by_guard": int(current["rejected_by_guard"][0]),
            "rejected_by_energy": int(current["rejected_by_energy"][0]),
            "energy_evaluations": int(current["energy_evaluations"][0]),
            "gradient_evaluations": int(current["gradient_evaluations"][0]),
            "retraction_attempts": int(current["retraction_attempts"][0]),
            "retraction_newton_iterations": int(current["retraction_newton_iterations"][0]),
            "guard_checks": int(current["guard_checks"][0]),
            "elapsed_seconds": float(current["elapsed_seconds"][0]),
            **metrics.as_row(),
            # Use a fixed exploratory threshold without assigning topological significance.
            "pairs_over_0_005": int(np.count_nonzero(lifetimes > 0.005)),
        }

    def _result(self, trajectory: np.ndarray, input_metadata: dict, rows: list[dict]) -> dict:
        """Return the point count, input source and extrema for results.json."""
        termination_code = int(rows[-1]["termination_code"])
        # Use all proposals, including Metropolis rejections, to measure the acceptance rate.
        return {
            "knot": self.shape.label,
            "point_count": int(np.count_nonzero(trajectory["frame"] == 0)),
            "input": input_metadata,
            "initial_energy": rows[0]["energy"],
            "final_energy": rows[-1]["energy"],
            "iterations": rows[-1]["iteration"],
            "accepted_steps": rows[-1]["accepted_step"],
            "saved_frame_count": len(rows),
            "acceptance_rate": (
                rows[-1]["accepted_step"] / rows[-1]["iteration"] if rows[-1]["iteration"] else 0.0
            ),
            "final_temperature": rows[-1]["temperature"],
            "resolved_initial_temperature": rows[0]["temperature"],
            "rejected_by_retraction": rows[-1]["rejected_by_retraction"],
            "rejected_by_guard": rows[-1]["rejected_by_guard"],
            "rejected_by_energy": rows[-1]["rejected_by_energy"],
            "energy_evaluations": rows[-1]["energy_evaluations"],
            "gradient_evaluations": rows[-1]["gradient_evaluations"],
            "retraction_attempts": rows[-1]["retraction_attempts"],
            "retraction_newton_iterations": rows[-1]["retraction_newton_iterations"],
            "guard_checks": rows[-1]["guard_checks"],
            "elapsed_seconds": rows[-1]["elapsed_seconds"],
            "termination_reason": TERMINATION_REASONS[termination_code],
            "converged": bool(rows[-1]["converged"]),
            "minimum_clearance": min(row["min_nonadjacent_edge_distance"] for row in rows),
            "minimum_transition_bound": min(
                # Aggregate bounds across all accepted transitions between saved frames.
                row["transition_clearance_lower_bound"]
                for row in rows
            ),
            "maximum_edge_error": max(row["max_edge_error"] for row in rows),
        }
