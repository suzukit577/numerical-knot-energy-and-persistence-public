#!/usr/bin/env python3
"""複数の名前付き初期形状について、検査付きエネルギー変形と 1 次 PH を統括する

一つの形状の計算は ``KnotEnergyFlowRun`` へ委ね、ここでは CLI とデータセット全体を扱う
"""

import argparse
import json
import subprocess
from pathlib import Path

from energy_flow_config import ENERGY_MODELS, ENERGY_REFERENCES, OPTIMIZERS, EnergyFlowConfig
from energy_flow_run import KnotEnergyFlowRun
from frame_persistence import FramePersistenceComputer
from initial_shape import (
    BUILT_IN_CURVES,
    DEFAULT_BUILT_IN_CURVES,
    GRID_DIAGRAMS,
    LATTICE_KNOTS,
    InitialShape,
)
from native_provenance import collect_native_provenance

PROJECT_ROOT = Path(__file__).resolve().parents[1]
GENERATOR = PROJECT_ROOT / ".build/numerics/knot-energy-flow"
RESAMPLER = PROJECT_ROOT / ".build/numerics/knot-resample-polygon"
COMPUTE_PD = PROJECT_ROOT / "analysis/compute_pd.py"


class EnergyFlowRunner:
    """複数の初期形状を順に計算し、共通のメタデータを書く"""

    def __init__(self, config: EnergyFlowConfig, shapes: tuple[InitialShape, ...]) -> None:
        self.config = config
        self.shapes = shapes
        self.persistence = FramePersistenceComputer(COMPUTE_PD)

    def run(self) -> None:
        # 異なるパラメータの部分結果が混ざらないよう、出力ルートの再利用を拒否する
        self.config.resolved_output_dir.mkdir(parents=True, exist_ok=False)
        # 一件でも失敗したら results.json を書かず、不完全なデータを完成扱いにしない
        results = [
            KnotEnergyFlowRun(
                self.config,
                shape,
                self.persistence,
                GENERATOR,
                RESAMPLER,
            ).run()
            for shape in self.shapes
        ]
        point_counts = {result["point_count"] for result in results}
        saved_frame_counts = {result["saved_frame_count"] for result in results}
        metadata = {
            # 互換用の共通値。点数が異なる場合は各 knots 要素の値を参照する
            "point_count": point_counts.pop() if len(point_counts) == 1 else None,
            "frame_count": (saved_frame_counts.pop() if len(saved_frame_counts) == 1 else None),
            "frame_count_limit": self.config.frame_count,
            "steps_per_frame": self.config.steps_per_frame,
            "maximum_iterations": self.config.maximum_iterations,
            "gradient_tolerance": self.config.gradient_tolerance,
            "relative_gradient_tolerance": self.config.relative_gradient_tolerance,
            "persistence_point_count": self.config.persistence_point_count,
            "optimizer": self.config.optimizer,
            "fixed_step_size": (
                # 手法に適用されない値は null とし、使用済みパラメータと誤読させない
                self.config.fixed_step_size if self.config.optimizer == "fixed-step" else None
            ),
            "random_seed": (
                self.config.random_seed if self.config.optimizer == "simulated-annealing" else None
            ),
            "initial_temperature": (
                self.config.initial_temperature
                if self.config.optimizer == "simulated-annealing"
                else None
            ),
            "initial_temperature_scale": (
                self.config.initial_temperature_scale
                if self.config.optimizer == "simulated-annealing"
                else None
            ),
            "cooling_rate": (
                self.config.cooling_rate if self.config.optimizer == "simulated-annealing" else None
            ),
            "minimum_temperature": (
                self.config.minimum_temperature
                if self.config.optimizer == "simulated-annealing"
                else None
            ),
            "annealing_displacement_fraction": (
                self.config.annealing_displacement_fraction
                if self.config.optimizer == "simulated-annealing"
                else None
            ),
            "energy_model": self.config.energy_model,
            "energy_reference": ENERGY_REFERENCES[self.config.energy_model],
            "exponent": self.config.exponent,
            "coefficient_field": "F2",
            # HomCloud には半径パラメータを渡すため、二乗半径との混同を防ぐ
            "parameter": "radius",
            "squared": False,
            "deformation": (
                f"constrained {self.config.energy_model} energy optimization on equilateral "
                f"polygons with {self.config.optimizer}"
            ),
            "transition_check": (
                "For every accepted substep, twice the maximum vertex displacement is "
                "smaller than the previous polygon's nonadjacent-edge clearance."
            ),
            "knot_type_statement": (
                "isotopy through polygonal embeddings relative to frame 0, conditional on "
                "the recorded floating-point clearance bounds"
            ),
            "initial_knot_warning": (
                "Input labels are descriptive only; initial knot types are not independently "
                "machine-certified."
            ),
            "provenance": collect_native_provenance(PROJECT_ROOT, (GENERATOR, RESAMPLER)),
            "knots": results,
        }
        (self.config.resolved_output_dir / "results.json").write_text(
            json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )


def initial_shapes(
    curves: list[str] | None,
    lattices: list[str],
    grids: list[str],
    inputs: list[str],
    torus_specs: list[str],
) -> tuple[InitialShape, ...]:
    """CLI 指定を入力一覧へ変換し、省略時は全組み込み例を使う"""
    shapes = [InitialShape.built_in(name) for name in (curves or ())]
    shapes.extend(InitialShape.lattice_from_spec(spec) for spec in lattices)
    shapes.extend(InitialShape.grid_from_spec(spec) for spec in grids)
    shapes.extend(InitialShape.torus_from_spec(spec) for spec in torus_specs)
    shapes.extend(InitialShape.from_spec(spec) for spec in inputs)
    if not shapes:
        # 修論の計算との連続性を保つ 2 形状は格子初期値を既定とし、
        # それ以外は媒介曲線から作る回帰用入力を残す
        shapes = [InitialShape.lattice_from_spec(name) for name in LATTICE_KNOTS]
        shapes.extend(InitialShape.built_in(name) for name in DEFAULT_BUILT_IN_CURVES)
    labels = [shape.label for shape in shapes]
    # label は出力ディレクトリ名になるため、上書き以前に重複を拒否する
    if len(labels) != len(set(labels)):
        raise ValueError("input labels must be unique")
    return tuple(shapes)


def main() -> None:
    """出力先、最適化条件、初期形状を検証してから実験を開始する"""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output_dir", type=Path, help="New directory for energy-flow outputs")
    parser.add_argument("--points", type=int, default=32, help="Vertices for built-in curves")
    parser.add_argument(
        "--frames",
        type=int,
        default=21,
        help="Maximum saved frames including endpoints; internal stop conditions end the run early",
    )
    parser.add_argument(
        "--steps-per-frame", type=int, default=5, help="Optimization attempts per saved frame"
    )
    parser.add_argument("--exponent", type=float, default=2.0, help="Energy exponent")
    parser.add_argument(
        "--gradient-tolerance",
        type=float,
        default=1e-8,
        help="Stop when the projected gradient norm is at most this value",
    )
    parser.add_argument(
        "--relative-gradient-tolerance",
        type=float,
        default=0.0,
        help="Stop relative to the initial projected-gradient norm; zero disables this rule",
    )
    parser.add_argument(
        "--ph-points",
        type=int,
        default=None,
        help="Arc-length samples passed to PH; defaults to polygon vertices",
    )
    parser.add_argument(
        "--optimizer",
        choices=OPTIMIZERS,
        default="gradient-descent",
        help="Optimization method",
    )
    parser.add_argument(
        "--fixed-step-size",
        type=float,
        default=1e-5,
        help="Step size used only by --optimizer fixed-step",
    )
    parser.add_argument("--random-seed", type=int, default=20241009)
    parser.add_argument("--initial-temperature", type=float, default=1.0)
    parser.add_argument(
        "--initial-temperature-scale",
        type=float,
        default=0.0,
        help="Set T0 to this multiple of the median trial energy change; zero disables",
    )
    parser.add_argument("--cooling-rate", type=float, default=0.995)
    parser.add_argument("--minimum-temperature", type=float, default=1e-8)
    parser.add_argument("--annealing-displacement-fraction", type=float, default=0.02)
    parser.add_argument(
        "--energy",
        choices=ENERGY_MODELS,
        default="scholtes",
        help="Energy model (default: scholtes)",
    )
    parser.add_argument(
        "--curve",
        action="append",
        choices=BUILT_IN_CURVES,
        help="Built-in curve; repeat to select more than one",
    )
    parser.add_argument(
        "--lattice",
        action="append",
        default=[],
        metavar="[LABEL=]NAME[@FACTOR]",
        help="Built-in cubic-lattice knot with optional edge subdivision",
    )
    parser.add_argument(
        "--torus",
        action="append",
        default=[],
        metavar="LABEL=P,Q",
        help="Named torus knot; P and Q must be coprime",
    )
    parser.add_argument(
        "--grid",
        action="append",
        default=[],
        metavar="[LABEL=]NAME[@FACTOR]",
        help=f"Grid diagram with optional edge subdivision; NAME: {', '.join(GRID_DIAGRAMS)}",
    )
    parser.add_argument(
        "--input",
        action="append",
        default=[],
        metavar="LABEL=PATH",
        help="Named x,y,z point file; repeat to add inputs",
    )
    args = parser.parse_args()
    try:
        config = EnergyFlowConfig(
            output_dir=args.output_dir,
            point_count=args.points,
            frame_count=args.frames,
            steps_per_frame=args.steps_per_frame,
            energy_model=args.energy,
            exponent=args.exponent,
            gradient_tolerance=args.gradient_tolerance,
            relative_gradient_tolerance=args.relative_gradient_tolerance,
            persistence_point_count=args.ph_points,
            optimizer=args.optimizer,
            fixed_step_size=args.fixed_step_size,
            random_seed=args.random_seed,
            initial_temperature=args.initial_temperature,
            initial_temperature_scale=args.initial_temperature_scale,
            cooling_rate=args.cooling_rate,
            minimum_temperature=args.minimum_temperature,
            annealing_displacement_fraction=args.annealing_displacement_fraction,
        )
        shapes = initial_shapes(args.curve, args.lattice, args.grid, args.input, args.torus)
    except ValueError as error:
        parser.error(str(error))
    try:
        EnergyFlowRunner(config, shapes).run()
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"run_knot_energy_flow: {error}\n")
    print(args.output_dir.resolve())


if __name__ == "__main__":
    main()
