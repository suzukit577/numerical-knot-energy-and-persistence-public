#!/usr/bin/env python3
"""同梱実験から GitHub 向けの比較図、動画、結果ページを生成する

保存済み CSV だけを読み、数値実験や PH を暗黙に再実行しない
"""

import argparse
import json
import os
import re
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
os.environ.setdefault("MPLCONFIGDIR", str(PROJECT_ROOT / ".cache/matplotlib"))

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from energy_flow_animation import EnergyFlowAnimation
from generate_multistart_report import comparison_figure as multistart_comparison_figure

LABELS = {
    "trefoil": "Trefoil",
    "figure-eight": "Figure-eight",
    "cinquefoil": "Cinquefoil",
}
TABLE_LABELS = {
    "trefoil": "三葉結び目",
    "figure-eight": "8 の字結び目",
    "cinquefoil": "五葉結び目",
}
COLORS = {"scholtes": "#7c3aed", "fukuhara": "#2563eb"}
ENERGY_LABELS = {"scholtes": "Scholtes 離散 Möbius", "fukuhara": "Fukuhara 型"}
TERMINATION_DESCRIPTIONS = {
    "gradient_tolerance": "射影勾配ノルムが閾値へ達した",
    "maximum_iterations": "反復上限へ達した",
    "step_rejected": "安全条件と減少条件を満たす次の更新を見つけられなかった",
    "invalid_gradient": "有限な勾配を計算できなかった",
    "temperature_floor": "焼きなまし温度が下限へ達した",
    "invalid_direction": "有限な探索方向を作れなかった",
}


def load_rows(path: Path) -> np.ndarray:
    """一行の場合も反復できる構造化配列として CSV を読む"""
    return np.atleast_1d(
        np.genfromtxt(
            path,
            delimiter=",",
            names=True,
            dtype=None,
            encoding="utf-8",
        )
    )


def load_dataset(root: Path) -> tuple[dict, dict[str, np.ndarray]]:
    """メタデータに列挙された実験だけを要約 CSV と対応付ける"""
    metadata = json.loads((root / "results.json").read_text(encoding="utf-8"))
    summaries = {
        entry["knot"]: load_rows(root / entry["knot"] / "summary.csv")
        for entry in metadata["knots"]
    }
    return metadata, summaries


def save_svg(figure: plt.Figure, output: Path) -> None:
    """Matplotlib の SVG を保存し、Git 管理用の行末規約へ正規化する"""
    # ID と作成日時を固定し、同じ入力から生成した SVG に無関係な差分を残さない
    with matplotlib.rc_context({"svg.hashsalt": "numerical-knot-energy-and-persistence"}):
        figure.savefig(
            output,
            format="svg",
            bbox_inches="tight",
            metadata={"Date": None},
        )
    # Matplotlib の版によっては SVG の一部の行末に空白が入る。図の内容は変えず、
    # 再生成直後にも formatter が差分を作らないテキスト表現へそろえる
    normalized = "\n".join(
        line.rstrip() for line in output.read_text(encoding="utf-8").splitlines()
    )
    output.write_text(normalized + "\n", encoding="utf-8")


def comparison_figure(datasets: list[tuple[dict, dict[str, np.ndarray]]], output: Path) -> None:
    """エネルギー減少率と初期図からの距離を同じ軸で比較する"""
    labels = list(LABELS)
    figure, axes = plt.subplots(2, len(labels), figsize=(12, 6), sharex=True)
    for column, label in enumerate(labels):
        for metadata, summaries in datasets:
            summary = summaries[label]
            model = metadata["energy_model"]
            axes[0, column].plot(
                summary["accepted_step"],
                summary["energy"] / summary["energy"][0],
                marker="o",
                color=COLORS[model],
                # 配布先に日本語フォントを要求せず、SVGを同じ見た目で再生成できるようにする
                label=model.capitalize(),
            )
            axes[1, column].plot(
                summary["accepted_step"],
                summary["bottleneck_from_initial"],
                marker="o",
                color=COLORS[model],
            )
        axes[0, column].set_title(LABELS[label])
        axes[0, column].grid(alpha=0.25)
        axes[1, column].grid(alpha=0.25)
        axes[1, column].set_xlabel("accepted step")
    axes[0, 0].set_ylabel("energy / initial energy")
    axes[1, 0].set_ylabel("bottleneck distance from initial PD")
    axes[0, 0].legend(frameon=False)
    figure.suptitle("Knot-energy descent and persistence-diagram displacement")
    figure.tight_layout()
    save_svg(figure, output)
    plt.close(figure)


def multistart_section(metadata: dict, knot_rows: np.ndarray) -> str:
    """初期値依存性の診断量を、過剰解釈を避ける注記とともに表にする"""
    lower, upper = metadata["deformation_parameter_range"]
    rows = []
    for row in knot_rows:
        knot = str(row["knot"])
        rows.append(
            f"| {TABLE_LABELS.get(knot, knot)} | "
            f"{100.0 * float(row['initial_energy_relative_spread']):.3f}% | "
            f"{float(row['final_energy_minimum']):.6g}–"
            f"{float(row['final_energy_maximum']):.6g} | "
            f"{100.0 * float(row['final_energy_relative_spread']):.3f}% | "
            f"{float(row['terminal_bottleneck_diameter']):.6g} | "
            f"{float(row['maximum_final_gradient_norm']):.6g} | "
            f"{float(row['minimum_transition_bound']):.6g} |"
        )
    return (
        """
## 初期値依存性

同じ閉多角形へ 3 通りの可逆線形変形を施し、それぞれから Scholtes エネルギーを同じ回数だけ降下させた。上段は規格化エネルギー、中段は各初期 PH 図からの Bottleneck 距離、下段は更新中の離隔下界を表す。

![複数初期値からのエネルギー・PH・離隔下界](assets/multistart-comparison.svg)

| 結び目 | 初期相対幅 | 終端エネルギー範囲 | 終端相対幅 | 終端 PH 図の直径 | 最大終端勾配 | 最小補間下界 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
"""
        + "\n".join(rows)
        + f"""

条件は各初期値 {metadata["point_count"]} 頂点、{metadata["frame_count"]} フレーム、フレーム間 {metadata["steps_per_frame"]} 更新試行。初期値は一つの可逆線形変形族のパラメータ区間 [{lower:g}, {upper:g}] から取った {metadata["start_count_per_knot"]} 点であり、広い初期値分布を代表しない。終端 PH 図の直径は、同じ結び目の {metadata["start_count_per_knot"]} 枚の終端図について求めた Bottleneck 距離の最大値である。

これは有限反復の比較であり、終端値を局所最小値とみなしてはいない。終端勾配が大きい場合や補間下界が小さい場合は、異なる収束先ではなく、降下途中または制約境界への接近を見ている可能性がある。
"""
    )


def readme_multistart_section(knot_rows: np.ndarray, run_rows: np.ndarray) -> str:
    """同梱データから README の初期値依存性の要約を作る"""
    summaries = {str(row["knot"]): row for row in knot_rows}
    figure_eight = summaries["figure-eight"]
    closest_run = min(
        (row for row in run_rows if str(row["knot"]) == "figure-eight"),
        key=lambda row: float(row["minimum_nonlocal_clearance"]),
    )
    return (
        "同梱した三初期値の比較では、8 の字結び目の終端エネルギーの"
        f"相対幅は {100.0 * float(figure_eight['final_energy_relative_spread']):.3f}% だった。"
        "添字差 3 以上の辺対に限った最小距離が最も小さい試行は"
        f" `{closest_run['label']}` で、その値は"
        f" {float(closest_run['minimum_nonlocal_clearance']):.3g} だった。"
        f"終端で全非隣接辺対のうち最小距離を与えたのは辺"
        f" {int(closest_run['final_clearance_edge_i'])} と"
        f" {int(closest_run['final_clearance_edge_j'])}（巡回添字差"
        f" {int(closest_run['final_clearance_index_separation'])}）である。"
        "これらは有限反復の終了状態であり、異なる局所最小値を見つけた証拠ではない。"
        "特に、頂点対エネルギーは辺の内部同士を直接反発させないため、"
        "勾配、最小距離を与えた辺対、棄却理由を併せて読む。"
    )


def replace_generated_section(document: str, name: str, content: str) -> str:
    """名前付き生成区間の本文だけを置き換える"""
    start = f"<!-- generated:{name}:start -->"
    end = f"<!-- generated:{name}:end -->"
    pattern = re.compile(rf"{re.escape(start)}.*?{re.escape(end)}", re.DOTALL)
    replacement = f"{start}\n{content}\n{end}"
    updated, count = pattern.subn(replacement, document)
    if count != 1:
        raise ValueError(f"expected one generated section: {name}")
    return updated


def report_markdown(
    datasets: list[tuple[dict, dict[str, np.ndarray]]],
    multistart_metadata: dict,
    multistart_rows: np.ndarray,
    animation_metadata: dict,
    animation_summary: np.ndarray,
) -> str:
    """比較条件と終端値を GitHub で読める表にまとめる"""
    rows = []
    animation_result = animation_metadata["knots"][0]
    termination = animation_result["termination_reason"]
    termination_description = TERMINATION_DESCRIPTIONS.get(termination, termination)
    animation_energy = ENERGY_LABELS.get(
        animation_metadata["energy_model"], animation_metadata["energy_model"]
    )
    exponents = {metadata["energy_model"]: metadata["exponent"] for metadata, _ in datasets}
    for metadata, summaries in datasets:
        for label in LABELS:
            summary = summaries[label]
            reduction = 100.0 * (summary["energy"][-1] / summary["energy"][0] - 1.0)
            rows.append(
                f"| {ENERGY_LABELS[metadata['energy_model']]} | {TABLE_LABELS[label]} | "
                f"{reduction:.2f}% | "
                f"{summary['bottleneck_from_initial'][-1]:.5f} | "
                f"{summary['normalized_persistence_entropy'][-1]:.3f} | "
                f"{np.min(summary['transition_clearance_lower_bound']):.5f} |"
            )
    point_counts = {metadata["point_count"] for metadata, _ in datasets}
    frame_limits = {metadata["frame_count_limit"] for metadata, _ in datasets}
    step_counts = {metadata["steps_per_frame"] for metadata, _ in datasets}
    condition = (
        f"{next(iter(point_counts))} 頂点、{next(iter(frame_limits))} フレーム、"
        f"フレーム間 {next(iter(step_counts))} 更新試行"
        if len(point_counts) == len(frame_limits) == len(step_counts) == 1
        else "条件は各 results.json に記録"
    )
    return (
        """# 数値計算の比較

このページは、同梱した小規模計算例を GitHub 上で比較するための静的レポートである。対話的なフレーム操作はローカル画面が担当する。目的関数は [Scholtes の離散 Möbius エネルギー](scholtes-mobius-energy.md) と [Fukuhara 型](fukuhara-type-energy.md)、パーシステンスエントロピーと図間距離は [PH 指標](persistence-metrics.md)、保存列は [出力データ](data-analysis.md) を参照。

![エネルギーとパーシステンス図距離の比較](assets/energy-ph-comparison.svg)

[![結び目変形と PH のアニメーション](assets/energy-ph-evolution.gif)](assets/energy-ph-evolution.mp4)

画像を選ぶと H.264 MP4 を開く。動画は """
        + f"{animation_result['point_count']} 頂点の格子三葉結び目を初期値とし、"
        + """青い実線で現在形状、灰色の破線でフレーム 0 を示す。`ENERGY DROP FROM START` は初期エネルギーからの減少率、`PH SHIFT FROM START` は初期 PH 図からの Bottleneck 距離、`NO-CROSSING MARGIN` は更新中の非隣接辺間距離の下界である。この下界は添字差 2 の辺対によって辺長 $h$ 以下に頭打ちすることがあるため、離れた strand 間の距離とは分けて読む。"""
        + f"{animation_energy}エネルギー（指数 {animation_metadata['exponent']:g}）は "
        + f"{animation_summary['energy'][0]:.3f} から {animation_summary['energy'][-1]:.3f} "
        + f"まで低下した。反復上限は {animation_metadata['maximum_iterations']} 回だが、"
        + f"{animation_result['iterations']} 回の試行（{animation_result['accepted_steps']} 回受理）で"
        + f"{termination_description}ため停止した。射影勾配ノルムは "
        + f"{animation_summary['gradient_norm'][0]:.3g} から "
        + f"{animation_summary['gradient_norm'][-1]:.3g} へ下がり、"
        + f"停止閾値は {animation_metadata['gradient_tolerance']:.3g} である。"
        + "終端形状を局所または大域的なミニマイザーとはみなしていない。"
        + "保存時刻の補間下界はすべて正で、"
        + "各受理更新も自己交差監視を通過している。"
        + """

| エネルギー | 初期形状 | エネルギー変化 | 最終 Bottleneck 距離 | 最終正規化エントロピー | 最小補間下界 |
| --- | --- | ---: | ---: | ---: | ---: |
"""
        + "\n".join(rows)
        + f"\n\n条件は {condition}、全長 1。Scholtes の離散 Möbius エネルギーは定義上指数 "
        + f"{exponents['scholtes']:g}、Fukuhara 型は指数 {exponents['fukuhara']:g} を用いた。"
        + "指数 2 の Fukuhara 型は、固定した頂点数と辺長では Scholtes エネルギーの正の定数倍と定数項だけ異なるため、"
        + "独立な比較にならない。ここでは目的関数の違いが軌道へ現れる指数 3 を選んだ。"
        + "値は実装確認用の有限標本であり、結び目型ごとの一般的傾向やエネルギー間の優劣を示さない。\n"
        + multistart_section(multistart_metadata, multistart_rows)
        + """
## 追加の比較実験

頂点数、最急降下、非線形共役勾配、焼きなまし、PH の等弧長標本数を分けた実験は `make numerical-study` で生成できる。固定刻みも任意指定できる。この結果は条件数と計算時間が利用者の指定で変わるため、同梱の静的表へは混ぜず、`output/analysis/numerical-study-local/study.csv` に保存する。列の定義は [出力データ](data-analysis.md#頂点数最適化法の比較出力)、実行条件は [セットアップと実行](getting-started.md#頂点数最適化法ph-標本数の比較) を参照。
"""
    )


def main() -> None:
    """入力例を読み、Git 管理する三種類のレポート資産を更新する"""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scholtes", type=Path, default=Path("examples/scholtes-flow"))
    parser.add_argument("--fukuhara", type=Path, default=Path("examples/fukuhara-flow"))
    parser.add_argument("--multistart", type=Path, default=Path("examples/multistart"))
    parser.add_argument("--animation", type=Path, default=Path("examples/lattice-flow"))
    parser.add_argument("--output-docs", type=Path, default=PROJECT_ROOT / "docs")
    parser.add_argument("--readme", type=Path, default=PROJECT_ROOT / "README.md")
    parser.add_argument("--skip-video", action="store_true")
    args = parser.parse_args()
    datasets = [load_dataset(args.scholtes), load_dataset(args.fukuhara)]
    multistart_metadata = json.loads((args.multistart / "results.json").read_text(encoding="utf-8"))
    multistart_rows = load_rows(args.multistart / "knot-summary.csv")
    multistart_run_rows = load_rows(args.multistart / "runs.csv")
    animation_metadata, animation_summaries = load_dataset(args.animation)
    animation_label = animation_metadata["knots"][0]["knot"]
    animation = EnergyFlowAnimation(
        trajectory=load_rows(args.animation / animation_label / "trajectory.csv"),
        summaries=animation_summaries[animation_label],
        pairs=load_rows(args.animation / animation_label / "pairs.csv"),
        display_name="Trefoil lattice polygon",
        energy_label=(
            f"{animation_metadata['energy_model']}-type energy "
            f"(a={animation_metadata['exponent']:g})"
        ),
    )
    assets = args.output_docs / "assets"
    assets.mkdir(parents=True, exist_ok=True)
    comparison_figure(datasets, assets / "energy-ph-comparison.svg")
    multistart_comparison_figure(
        args.multistart,
        multistart_metadata,
        assets / "multistart-comparison.svg",
    )
    if not args.skip_video:
        animation.write(assets / "energy-ph-evolution.gif", assets / "energy-ph-evolution.mp4")
    (args.output_docs / "numerical-results.md").write_text(
        report_markdown(
            datasets,
            multistart_metadata,
            multistart_rows,
            animation_metadata,
            animation_summaries[animation_label],
        ),
        encoding="utf-8",
    )
    readme = args.readme.read_text(encoding="utf-8")
    args.readme.write_text(
        replace_generated_section(
            readme,
            "multistart",
            readme_multistart_section(multistart_rows, multistart_run_rows),
        ),
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
