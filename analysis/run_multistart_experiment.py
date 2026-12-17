#!/usr/bin/env python3
"""複数の可逆変形を初期値として Scholtes エネルギー降下を比較する

C++ が生成する、アンビエント・イソトピーで結ばれた初期形状を既存の処理へ渡し、
終端エネルギーのばらつきと終端パーシステンス図の直径を集計する
"""

import argparse
import json
import subprocess
from dataclasses import dataclass
from itertools import combinations
from pathlib import Path

import numpy as np
from energy_flow_config import EnergyFlowConfig
from initial_shape import BUILT_IN_CURVES, InitialShape
from persistence_metrics import PersistenceMetrics
from result_tables import read_pairs, write_rows
from run_knot_energy_flow import EnergyFlowRunner

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFORMATION_GENERATOR = PROJECT_ROOT / ".build/numerics/knot-deformation"
DEFAULT_KNOTS = ("trefoil", "figure-eight", "cinquefoil")
# 単一パラメータという制約は残るが、数値誤差程度の初期値差にならない幅をとる
DEFORMATION_PARAMETER_RANGE = (-0.15, 0.15)


@dataclass(frozen=True)
class StartRecord:
    """一つの初期配置と、その生成条件を対応付ける"""

    label: str
    knot: str
    start_index: int
    deformation_parameter: float
    points_path: Path

    def as_row(self, root: Path) -> dict[str, str | float | int]:
        """出力ディレクトリからの相対パスを持つ再現用の行へ変換する"""
        return {
            "label": self.label,
            "knot": self.knot,
            "start_index": self.start_index,
            "deformation_parameter": self.deformation_parameter,
            "points_file": str(self.points_path.relative_to(root)),
        }


class MultiStartExperiment:
    """初期値生成、Scholtes 降下、終端比較を一つの実験として統括する"""

    def __init__(
        self,
        output_dir: Path,
        knots: tuple[str, ...],
        point_count: int,
        start_count: int,
        frame_count: int,
        steps_per_frame: int,
    ) -> None:
        self.output_dir = output_dir.resolve()
        self.knots = knots
        self.point_count = point_count
        self.start_count = start_count
        self.frame_count = frame_count
        self.steps_per_frame = steps_per_frame

    def run(self) -> None:
        """既存出力を上書きせず、入力生成から集計までを順に実行する"""
        self.output_dir.mkdir(parents=True, exist_ok=False)
        starts = self._generate_starts()
        write_rows(
            self.output_dir / "starts.csv",
            [start.as_row(self.output_dir) for start in starts],
        )

        energy_dir = self.output_dir / "energy-flow"
        config = EnergyFlowConfig(
            energy_dir,
            self.point_count,
            self.frame_count,
            self.steps_per_frame,
            "scholtes",
            2.0,
        )
        # 外部点列として渡すことで、すべての初期値が同じ正規化、等辺化、型監視を通る
        shapes = tuple(
            InitialShape.from_spec(f"{start.label}={start.points_path}") for start in starts
        )
        EnergyFlowRunner(config, shapes).run()

        run_rows, terminal_pairs = self._collect_runs(starts, energy_dir)
        knot_rows = self._collect_knot_summaries(run_rows, terminal_pairs)
        write_rows(self.output_dir / "runs.csv", run_rows)
        write_rows(self.output_dir / "knot-summary.csv", knot_rows)
        metadata = {
            "experiment": "Scholtes multi-start energy descent",
            "energy_model": "scholtes",
            "exponent": 2.0,
            "point_count": self.point_count,
            "start_count_per_knot": self.start_count,
            "frame_count": self.frame_count,
            "steps_per_frame": self.steps_per_frame,
            "maximum_iterations": (self.frame_count - 1) * self.steps_per_frame,
            "gradient_tolerance": config.gradient_tolerance,
            "knots": list(self.knots),
            "start_generation": (
                "positive-determinant invertible linear maps applied to approximate "
                "arc-length samples, with length normalization"
            ),
            "deformation_parameter_range": list(DEFORMATION_PARAMETER_RANGE),
            "comparison_scope": (
                "numerical terminal states from the recorded finite runs; not a proof of "
                "uniqueness or convergence"
            ),
            "starts": [start.as_row(self.output_dir) for start in starts],
        }
        (self.output_dir / "results.json").write_text(
            json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )

    def _generate_starts(self) -> tuple[StartRecord, ...]:
        """各曲線のアンビエント・イソトピーを C++ で生成し、開始点列として固定する"""
        starts_dir = self.output_dir / "starts"
        starts_dir.mkdir()
        records: list[StartRecord] = []
        for knot in self.knots:
            knot_dir = starts_dir / knot
            knot_dir.mkdir()
            trajectory_path = knot_dir / "deformation.csv"
            with trajectory_path.open("w", encoding="utf-8") as output:
                subprocess.run(
                    [
                        str(DEFORMATION_GENERATOR),
                        knot,
                        str(self.point_count),
                        str(self.start_count),
                        str(DEFORMATION_PARAMETER_RANGE[0]),
                        str(DEFORMATION_PARAMETER_RANGE[1]),
                        "arclength",
                    ],
                    check=True,
                    text=True,
                    stdout=output,
                )
            trajectory = np.atleast_1d(np.genfromtxt(trajectory_path, delimiter=",", names=True))
            for start_index in range(self.start_count):
                current = trajectory[trajectory["frame"] == start_index]
                points = np.column_stack((current["x"], current["y"], current["z"]))
                if len(points) != self.point_count:
                    raise ValueError(f"incomplete start {start_index} for {knot}")
                points_path = knot_dir / f"start-{start_index:02d}.txt"
                # C++ 出力の十進座標を固定し、後段の実験が同じ点列を再利用できるようにする
                np.savetxt(points_path, points, fmt="%.17g")
                records.append(
                    StartRecord(
                        label=f"{knot}-start-{start_index:02d}",
                        knot=knot,
                        start_index=start_index,
                        deformation_parameter=float(current["parameter"][0]),
                        points_path=points_path,
                    )
                )
        return tuple(records)

    def _collect_runs(
        self, starts: tuple[StartRecord, ...], energy_dir: Path
    ) -> tuple[list[dict], dict[str, np.ndarray]]:
        """各試行の終端量と、結び目型内で比較する終端 PH 図を読む"""
        rows: list[dict] = []
        terminal_pairs: dict[str, np.ndarray] = {}
        for start in starts:
            run_dir = energy_dir / start.label
            summary = np.atleast_1d(
                np.genfromtxt(run_dir / "summary.csv", delimiter=",", names=True)
            )
            initial_energy = float(summary["energy"][0])
            final_energy = float(summary["energy"][-1])
            rows.append(
                {
                    "label": start.label,
                    "knot": start.knot,
                    "start_index": start.start_index,
                    "deformation_parameter": start.deformation_parameter,
                    "initial_energy": initial_energy,
                    "final_energy": final_energy,
                    "energy_reduction_fraction": 1.0 - final_energy / initial_energy,
                    "accepted_steps": int(summary["accepted_step"][-1]),
                    "energy_evaluations": int(summary["energy_evaluations"][-1]),
                    "gradient_evaluations": int(summary["gradient_evaluations"][-1]),
                    "retraction_attempts": int(summary["retraction_attempts"][-1]),
                    "retraction_newton_iterations": int(
                        summary["retraction_newton_iterations"][-1]
                    ),
                    "guard_checks": int(summary["guard_checks"][-1]),
                    "elapsed_seconds": float(summary["elapsed_seconds"][-1]),
                    "rejected_by_retraction": int(summary["rejected_by_retraction"][-1]),
                    "rejected_by_guard": int(summary["rejected_by_guard"][-1]),
                    "rejected_by_energy": int(summary["rejected_by_energy"][-1]),
                    "final_gradient_norm": float(summary["gradient_norm"][-1]),
                    "minimum_clearance": float(np.min(summary["min_nonadjacent_edge_distance"])),
                    "minimum_nonlocal_clearance": float(np.min(summary["nonlocal_clearance"])),
                    "final_clearance_edge_i": int(summary["min_clearance_edge_i"][-1]),
                    "final_clearance_edge_j": int(summary["min_clearance_edge_j"][-1]),
                    "final_clearance_index_separation": int(
                        summary["min_clearance_index_separation"][-1]
                    ),
                    "minimum_transition_bound": float(
                        np.min(summary["transition_clearance_lower_bound"])
                    ),
                    "maximum_bottleneck_from_initial": float(
                        np.max(summary["bottleneck_from_initial"])
                    ),
                    "final_bottleneck_from_initial": float(summary["bottleneck_from_initial"][-1]),
                    "final_total_persistence": float(summary["total_persistence"][-1]),
                    "final_normalized_entropy": float(
                        summary["normalized_persistence_entropy"][-1]
                    ),
                }
            )
            terminal_frame = int(summary["frame"][-1])
            terminal_pairs[start.label] = read_pairs(
                run_dir / "frames" / f"frame-{terminal_frame:03d}-h1" / "pairs.csv"
            )
        return rows, terminal_pairs

    def _collect_knot_summaries(
        self, run_rows: list[dict], terminal_pairs: dict[str, np.ndarray]
    ) -> list[dict]:
        """同じ結び目型の終端エネルギー幅と終端 PH 図の直径を求める"""
        summaries: list[dict] = []
        for knot in self.knots:
            rows = [row for row in run_rows if row["knot"] == knot]
            initial_energies = np.array([row["initial_energy"] for row in rows], dtype=float)
            final_energies = np.array([row["final_energy"] for row in rows], dtype=float)
            bottleneck_diameter = 0.0
            wasserstein_diameter = 0.0
            for first, second in combinations(rows, 2):
                metrics = PersistenceMetrics.compute(
                    terminal_pairs[first["label"]], terminal_pairs[second["label"]]
                )
                bottleneck_diameter = max(bottleneck_diameter, metrics.bottleneck_from_reference)
                wasserstein_diameter = max(wasserstein_diameter, metrics.wasserstein_from_reference)
            energy_spread = float(np.ptp(final_energies))
            initial_energy_spread = float(np.ptp(initial_energies))
            summaries.append(
                {
                    "knot": knot,
                    "start_count": len(rows),
                    "initial_energy_minimum": float(np.min(initial_energies)),
                    "initial_energy_maximum": float(np.max(initial_energies)),
                    "initial_energy_spread": initial_energy_spread,
                    "initial_energy_relative_spread": initial_energy_spread
                    / max(float(np.min(np.abs(initial_energies))), 1e-15),
                    "final_energy_minimum": float(np.min(final_energies)),
                    "final_energy_maximum": float(np.max(final_energies)),
                    "final_energy_spread": energy_spread,
                    "final_energy_relative_spread": energy_spread
                    / max(float(np.min(np.abs(final_energies))), 1e-15),
                    "terminal_bottleneck_diameter": bottleneck_diameter,
                    "terminal_wasserstein_diameter": wasserstein_diameter,
                    "minimum_clearance": min(row["minimum_clearance"] for row in rows),
                    "minimum_nonlocal_clearance": min(
                        row["minimum_nonlocal_clearance"] for row in rows
                    ),
                    "minimum_transition_bound": min(
                        row["minimum_transition_bound"] for row in rows
                    ),
                    "total_guard_rejections": sum(row["rejected_by_guard"] for row in rows),
                    "maximum_final_gradient_norm": max(row["final_gradient_norm"] for row in rows),
                }
            )
        return summaries


def main() -> None:
    """実験規模と結び目集合を検証してから multi-start 計算を始める"""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output_dir", type=Path, help="New directory for multi-start outputs")
    parser.add_argument(
        "--knot",
        action="append",
        choices=BUILT_IN_CURVES,
        help="Built-in curve; repeat to select more than one",
    )
    parser.add_argument("--points", type=int, default=32, help="Vertices per start")
    parser.add_argument("--starts", type=int, default=3, help="Starts per knot")
    parser.add_argument("--frames", type=int, default=9, help="Saved energy-flow frames")
    parser.add_argument("--steps-per-frame", type=int, default=2)
    args = parser.parse_args()
    knots = tuple(args.knot or DEFAULT_KNOTS)
    if len(knots) != len(set(knots)):
        parser.error("--knot values must be unique")
    if not 2 <= args.starts <= 12:
        parser.error("--starts must lie in [2, 12]")
    try:
        # 共通設定クラスでも点数、フレーム数、ステップ数を同じ規約で検証する
        EnergyFlowConfig(
            args.output_dir / "energy-flow",
            args.points,
            args.frames,
            args.steps_per_frame,
            "scholtes",
            2.0,
        )
        MultiStartExperiment(
            args.output_dir,
            knots,
            args.points,
            args.starts,
            args.frames,
            args.steps_per_frame,
        ).run()
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"run_multistart_experiment: {error}\n")
    print(args.output_dir.resolve())


if __name__ == "__main__":
    main()
