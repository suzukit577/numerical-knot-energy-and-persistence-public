"""フレーム列に沿った PH 計算と基準図からの指標を一貫して管理する

一つの点群を HomCloud へ渡す処理は ``FramePersistenceComputer`` に任せ、
ここでは frame 0 の固定と時系列 CSV 用の行生成だけを担当する
"""

from dataclasses import dataclass
from pathlib import Path

import numpy as np
from frame_persistence import FramePersistence, FramePersistenceComputer
from persistence_metrics import PersistenceMetrics


@dataclass(frozen=True)
class PersistenceFrameAnalysis:
    """一つのフレームについて、PH、指標、出力行をまとめて保持する"""

    persistence: FramePersistence
    metrics: PersistenceMetrics
    pair_rows: tuple[dict[str, float | int], ...]


class PersistenceSeriesAnalyzer:
    """frame 0 を基準図に固定して、連続するフレームを順に解析する"""

    def __init__(self, computer: FramePersistenceComputer, frames_dir: Path) -> None:
        self.computer = computer
        self.frames_dir = frames_dir
        self._reference_pairs: np.ndarray | None = None
        self._next_frame = 0

    def analyze(self, frame: int, time: float, points: np.ndarray) -> PersistenceFrameAnalysis:
        """フレーム番号と保存先を対応させ、基準図からの指標を返す"""
        # 順不同の呼出しを許すと frame 0 以外が基準図になり得るため、連番を不変条件にする
        if frame != self._next_frame:
            raise ValueError(f"expected persistence frame {self._next_frame}, got {frame}")
        points_path = self.frames_dir / f"frame-{frame:03d}.txt"
        output_dir = self.frames_dir / f"frame-{frame:03d}-h1"
        persistence = self.computer.compute(points, points_path, output_dir)
        if self._reference_pairs is None:
            # 距離の意味を全時刻で固定し、隣接フレーム間の逐次差分へ変えない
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
