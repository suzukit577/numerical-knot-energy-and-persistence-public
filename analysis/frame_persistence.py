"""Connect one saved frame to a separate HomCloud process.

Fix the point cloud, compute PH and read finite pairs. Callers configure runs and aggregate time series.
"""

import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from result_tables import read_pairs


@dataclass(frozen=True)
class FramePersistence:
    """Store finite degree-one pairs and lifetimes for one frame."""

    pairs: np.ndarray

    @property
    def lifetimes(self) -> np.ndarray:
        if len(self.pairs) == 0:
            return np.empty(0)
        return self.pairs[:, 1] - self.pairs[:, 0]


class FramePersistenceComputer:
    """Save the point cloud and compute PH in a separate HomCloud process."""

    def __init__(self, executable: Path) -> None:
        self.executable = executable

    def compute(self, points: np.ndarray, points_path: Path, output_dir: Path) -> FramePersistence:
        # Keep the exact decimal input passed to the subprocess so each frame can be
        # reproduced without the original in-memory NumPy array.
        np.savetxt(points_path, points, fmt="%.17g")
        completed = subprocess.run(
            [sys.executable, str(self.executable), str(points_path), str(output_dir)],
            check=False,
            text=True,
            capture_output=True,
        )
        if completed.returncode != 0:
            # Include PH degeneracy and dependency errors in the log alongside the exit code.
            detail = completed.stderr.strip() or completed.stdout.strip() or "no subprocess output"
            raise ValueError(f"persistence computation failed: {detail}")
        return FramePersistence(read_pairs(output_dir / "pairs.csv"))
