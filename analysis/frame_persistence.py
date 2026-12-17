"""一つの保存フレームと HomCloud 計算プロセスの境界を定義する

実験設定や時系列の集計は扱わず、点群の固定、PH 計算、有限対の読込だけを担当する
"""

import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from result_tables import read_pairs


@dataclass(frozen=True)
class FramePersistence:
    """1 フレーム分の有限 1 次対と寿命をまとめて持つ"""

    pairs: np.ndarray

    @property
    def lifetimes(self) -> np.ndarray:
        if len(self.pairs) == 0:
            return np.empty(0)
        return self.pairs[:, 1] - self.pairs[:, 0]


class FramePersistenceComputer:
    """点群を保存し、独立プロセスの HomCloud で PH を計算する"""

    def __init__(self, executable: Path) -> None:
        self.executable = executable

    def compute(self, points: np.ndarray, points_path: Path, output_dir: Path) -> FramePersistence:
        # サブプロセスへ渡す十進表現の点群をそのまま保存し、メモリ上の NumPy 配列に
        # 依存せず各 PH フレームを再現できるようにする
        np.savetxt(points_path, points, fmt="%.17g")
        completed = subprocess.run(
            [sys.executable, str(self.executable), str(points_path), str(output_dir)],
            check=False,
            text=True,
            capture_output=True,
        )
        if completed.returncode != 0:
            # PH 側の退化や依存関係エラーを、単なる終了コードにせず実験ログへ返す
            detail = completed.stderr.strip() or completed.stdout.strip() or "no subprocess output"
            raise ValueError(f"persistence computation failed: {detail}")
        return FramePersistence(read_pairs(output_dir / "pairs.csv"))
