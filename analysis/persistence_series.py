"""Compute PH across frames and measure changes from the baseline.

FramePersistenceComputer passes one point cloud to HomCloud. This module fixes
the reference at frame zero and constructs time-series rows.
"""

from dataclasses import dataclass
from pathlib import Path

import numpy as np
from frame_persistence import FramePersistence, FramePersistenceComputer
from persistence_metrics import PersistenceMetrics


@dataclass(frozen=True)
class PersistenceFrameAnalysis:
    """Collect a frame's diagram, metrics and output rows."""

    persistence: FramePersistence
    metrics: PersistenceMetrics
    pair_rows: tuple[dict[str, float | int], ...]


class PersistenceSeriesAnalyzer:
    """Process consecutive frames with frame zero as the fixed reference."""

    def __init__(self, computer: FramePersistenceComputer, frames_dir: Path) -> None:
        self.computer = computer
        self.frames_dir = frames_dir
        self._reference_pairs: np.ndarray | None = None
        self._next_frame = 0

    def analyze(self, frame: int, time: float, points: np.ndarray) -> PersistenceFrameAnalysis:
        """Associate a frame with its directory and return metrics against the reference."""
        # Require consecutive indices so an out-of-order call cannot redefine the baseline.
        if frame != self._next_frame:
            raise ValueError(f"expected persistence frame {self._next_frame}, got {frame}")
        points_path = self.frames_dir / f"frame-{frame:03d}.txt"
        output_dir = self.frames_dir / f"frame-{frame:03d}-h1"
        persistence = self.computer.compute(points, points_path, output_dir)
        if self._reference_pairs is None:
            # Always compare with the first diagram, even when adjacent frames differ little.
            self._reference_pairs = persistence.pairs.copy()
        metrics = PersistenceMetrics.compute(persistence.pairs, self._reference_pairs)
        pair_rows = tuple(
            {
                "frame": frame,
                "time": time,
                "birth_radius": float(birth),
                "death_radius": float(death),
                "persistence": float(death - birth),
            }
            for birth, death in persistence.pairs
        )
        self._next_frame += 1
        return PersistenceFrameAnalysis(persistence, metrics, pair_rows)
