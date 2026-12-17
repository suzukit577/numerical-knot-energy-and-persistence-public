#!/usr/bin/env python3
"""Generate an invertible deformation and save degree-one PH and geometry per frame.

Use positive-determinant linear maps for this comparison without running energy descent.
"""

import argparse
import json
import subprocess
from pathlib import Path

import numpy as np
from frame_persistence import FramePersistenceComputer
from knot_geometry import minimum_nonadjacent_edge_distance
from native_provenance import collect_native_provenance
from persistence_series import PersistenceSeriesAnalyzer
from result_tables import write_pair_rows, write_rows

PROJECT_ROOT = Path(__file__).resolve().parents[1]
GENERATOR = PROJECT_ROOT / ".build/numerics/knot-deformation"
COMPUTE_PD = PROJECT_ROOT / "analysis/compute_pd.py"


class DeformationRunner:
    """Coordinate the linear map, framewise PH and serialization."""

    def __init__(self, output_dir: Path, count: int, frames: int) -> None:
        self.output_dir = output_dir.resolve()
        self.count = count
        self.frames = frames

    def run(self) -> None:
        # Treat a dataset as one computation. A fresh output directory prevents accidental
        # mixing of frames generated with different settings.
        self.output_dir.mkdir(parents=True, exist_ok=False)
        results = [self.run_knot(knot) for knot in ("trefoil", "figure-eight")]
        metadata = {
            "point_count": self.count,
            "frame_count": self.frames,
            "coefficient_field": "F2",
            "parameter": "radius",
            "squared": False,
            "deformation": "positive-determinant invertible linear maps with length normalization",
            "knot_type_guarantee": "relative ambient isotopy from frame 0",
            "provenance": collect_native_provenance(PROJECT_ROOT, (GENERATOR,)),
            "knots": results,
        }
        (self.output_dir / "results.json").write_text(
            json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )

    def run_knot(self, knot: str) -> dict:
        """Use matching frame indices for one parametric curve's geometry and PH."""
        knot_dir = self.output_dir / knot
        knot_dir.mkdir()
        trajectory_path = knot_dir / "trajectory.csv"
        with trajectory_path.open("w", encoding="utf-8") as output:
            subprocess.run(
                [str(GENERATOR), knot, str(self.count), str(self.frames)],
                check=True,
                text=True,
                stdout=output,
            )
        trajectory = np.genfromtxt(trajectory_path, delimiter=",", names=True)
        summary_rows: list[dict] = []
        pair_rows: list[dict] = []
        frames_dir = knot_dir / "frames"
        frames_dir.mkdir()
        persistence_series = PersistenceSeriesAnalyzer(
            FramePersistenceComputer(COMPUTE_PD), frames_dir
        )
        for frame in range(self.frames):
            current = trajectory[trajectory["frame"] == frame]
            points = np.column_stack((current["x"], current["y"], current["z"]))
            # Compute PH on the labeled vertex cloud without using polygon edges.
            frame_analysis = persistence_series.analyze(frame, float(current["time"][0]), points)
            pair_rows.extend(frame_analysis.pair_rows)
            # The native CSV repeats diagnostics on every vertex row. Index zero supplies
            # frame-wide values and has no special geometric role here.
            summary_rows.append(
                {
                    "frame": frame,
                    "time": float(current["time"][0]),
                    "ambient_determinant": float(current["ambient_determinant"][0]),
                    "polygon_length": float(current["polygon_length"][0]),
                    "min_nonadjacent_edge_distance": minimum_nonadjacent_edge_distance(points),
                    **frame_analysis.metrics.as_row(),
                    # Keep the exploratory threshold fixed for comparison with the reference report.
                    # Interpret threshold-dependent counts separately from the full persistence diagram.
                    "pairs_over_0_005": int(
                        np.count_nonzero(frame_analysis.persistence.lifetimes > 0.005)
                    ),
                }
            )
        write_rows(knot_dir / "summary.csv", summary_rows)
        write_pair_rows(knot_dir / "pairs.csv", pair_rows)
        return {
            "knot": knot,
            "minimum_clearance": min(row["min_nonadjacent_edge_distance"] for row in summary_rows),
            "minimum_ambient_determinant": min(row["ambient_determinant"] for row in summary_rows),
        }


def main() -> None:
    """Validate CLI options before creating a deformation dataset."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output_dir", type=Path, help="New directory for deformation outputs")
    parser.add_argument("--points", type=int, default=64, help="Polygon vertices per knot")
    parser.add_argument("--frames", type=int, default=21, help="Number of deformation frames")
    args = parser.parse_args()
    if args.points < 8 or args.frames < 2:
        parser.error("--points must be at least 8 and --frames at least 2")
    try:
        DeformationRunner(args.output_dir, args.points, args.frames).run()
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"run_knot_deformation: {error}\n")
    print(args.output_dir.resolve())


if __name__ == "__main__":
    main()
