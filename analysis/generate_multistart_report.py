#!/usr/bin/env python3
"""保存済み multi-start 実験から、エネルギー・PH 比較図と要約を生成する

数値計算と HomCloud は再実行せず、実験ディレクトリの CSV と JSON だけを読む
"""

import argparse
import json
import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
os.environ.setdefault("MPLCONFIGDIR", str(PROJECT_ROOT / ".cache/matplotlib"))

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt

DISPLAY_NAMES = {
    "unknot": "Unknot",
    "trefoil": "Trefoil",
    "figure-eight": "Figure-eight",
    "cinquefoil": "Cinquefoil",
    "septfoil": "Septfoil",
    "torus-3-4": "T(3,4)",
}


def load_rows(path: Path) -> np.ndarray:
    """一行の場合も反復できる構造化配列として CSV を読む"""
    # 結び目名と数値列が混在するため、既定の float 固定ではなく列ごとに型を推定する
    return np.atleast_1d(
        np.genfromtxt(
            path,
            delimiter=",",
            names=True,
            dtype=None,
            encoding="utf-8",
        )
    )


def save_svg(figure: plt.Figure, output: Path) -> None:
    """SVG の行末を正規化し、同じ環境で再生成した差分を抑える"""
    # ID と作成日時を固定し、同じ入力から生成した SVG に無関係な差分を残さない
    with matplotlib.rc_context({"svg.hashsalt": "numerical-knot-energy-and-persistence"}):
        figure.savefig(
            output,
            format="svg",
            bbox_inches="tight",
            metadata={"Date": None},
        )
    normalized = "\n".join(
        line.rstrip() for line in output.read_text(encoding="utf-8").splitlines()
    )
    output.write_text(normalized + "\n", encoding="utf-8")


def comparison_figure(root: Path, metadata: dict, output: Path) -> None:
    """結び目型ごとに全初期値の規格化エネルギーと PH 距離を重ねる"""
    knots = metadata["knots"]
    start_count = metadata["start_count_per_knot"]
    figure, axes = plt.subplots(3, len(knots), figsize=(4.2 * len(knots), 8.2), squeeze=False)
    colors = plt.get_cmap("viridis")(np.linspace(0.12, 0.88, start_count))
    for column, knot in enumerate(knots):
        knot_starts = [start for start in metadata["starts"] if start["knot"] == knot]
        for start in knot_starts:
            summary = load_rows(root / "energy-flow" / start["label"] / "summary.csv")
            index = int(start["start_index"])
            legend = f"start {index + 1}, p={float(start['deformation_parameter']):.2f}"
            axes[0, column].plot(
                summary["accepted_step"],
                summary["energy"] / summary["energy"][0],
                marker="o",
                color=colors[index],
                label=legend,
            )
            axes[1, column].plot(
                summary["accepted_step"],
                summary["bottleneck_from_initial"],
                marker="o",
                color=colors[index],
            )
            axes[2, column].semilogy(
                summary["accepted_step"],
                summary["transition_clearance_lower_bound"],
                marker="o",
                color=colors[index],
            )
        axes[0, column].set_title(DISPLAY_NAMES.get(knot, knot))
        for row in range(3):
            axes[row, column].grid(alpha=0.25)
        axes[2, column].set_xlabel("accepted step")
    axes[0, 0].set_ylabel("energy / initial energy")
    axes[1, 0].set_ylabel("bottleneck distance from each initial PD")
    axes[2, 0].set_ylabel("transition clearance lower bound")
    axes[0, 0].legend(frameon=False, fontsize=8)
    figure.suptitle("Scholtes energy descent from reversibly deformed starts")
    figure.tight_layout()
    save_svg(figure, output)
    plt.close(figure)


def report_markdown(metadata: dict, knot_rows: np.ndarray) -> str:
    """終端値のばらつきと解釈上の限界を GitHub 向けにまとめる"""
    rows = []
    for row in knot_rows:
        rows.append(
            f"| {DISPLAY_NAMES.get(str(row['knot']), str(row['knot']))} | "
            f"{int(row['start_count'])} | "
            f"{float(row['final_energy_minimum']):.6g}–"
            f"{float(row['final_energy_maximum']):.6g} | "
            f"{100.0 * float(row['final_energy_relative_spread']):.3f}% | "
            f"{float(row['terminal_bottleneck_diameter']):.6g} | "
            f"{float(row['maximum_final_gradient_norm']):.6g} | "
            f"{float(row['minimum_transition_bound']):.6g} |"
        )
    return (
        """# Scholtes エネルギーの multi-start 比較

同じ媒介曲線へ正の行列式をもつ異なる線形写像を適用し、全長を正規化した配置から Scholtes の離散 Möbius エネルギーを降下させた。各更新では、等辺制約と非隣接辺間距離に基づく型保存条件を検査している。

![Multi-start comparison](multistart-comparison.svg)

| 結び目 | 初期値数 | 終端エネルギー範囲 | 相対幅 | 終端 PH 図の直径 | 最大終端勾配 | 最小補間下界 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
"""
        + "\n".join(rows)
        + f"""

条件は各初期値 {metadata["point_count"]} 頂点、{metadata["frame_count"]} フレーム、フレーム間 {metadata["steps_per_frame"]} 受理ステップ。終端 PH 図の直径は、同じ結び目型に属する終端パーシステンス図間の Bottleneck 距離の最大値である。

これは有限反復・倍精度計算の比較であり、局所最小値への収束、終端形状の相異、収束先の個数、結び目型ごとの一般的傾向を証明しない。終端勾配が大きい試行や離隔下界が小さい試行は、終端エネルギーだけで収束先を論じられない。初期形状の生成、各試行の値、結び目型ごとの集計は、それぞれ [`starts.csv`](starts.csv)、[`runs.csv`](runs.csv)、[`knot-summary.csv`](knot-summary.csv) に保存している。
"""
    )


def main() -> None:
    """multi-start 出力を読み、同じディレクトリに静的レポートを追加する"""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("experiment_dir", type=Path)
    args = parser.parse_args()
    root = args.experiment_dir.resolve()
    metadata = json.loads((root / "results.json").read_text(encoding="utf-8"))
    knot_rows = load_rows(root / "knot-summary.csv")
    comparison_figure(root, metadata, root / "multistart-comparison.svg")
    (root / "report.md").write_text(report_markdown(metadata, knot_rows), encoding="utf-8")
    print(root / "report.md")


if __name__ == "__main__":
    main()
