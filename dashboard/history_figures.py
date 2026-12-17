"""保存済み要約表から、幾何、エネルギー、PH の時系列図を作る

同期アニメーションとは分離し、フレーム単位の要約列だけに依存する
"""

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots


def deformation_history_figure(summary: pd.DataFrame) -> go.Figure:
    """可逆写像実験の離隔距離と PH 要約を描く"""
    figure = make_subplots(
        rows=1,
        cols=3,
        subplot_titles=("幾何的余裕", "PH の大きさ", "初期図からの距離"),
    )
    figure.add_trace(
        go.Scatter(
            x=summary["time"],
            y=summary["min_nonadjacent_edge_distance"],
            mode="lines+markers",
            name="非隣接辺間距離",
        ),
        row=1,
        col=1,
    )
    figure.add_trace(
        go.Scatter(
            x=summary["time"],
            y=summary["max_persistence"],
            mode="lines+markers",
            name="最大存続時間",
        ),
        row=1,
        col=2,
    )
    figure.add_trace(
        go.Scatter(
            x=summary["time"],
            y=summary["total_persistence"],
            mode="lines+markers",
            name="総存続時間",
        ),
        row=1,
        col=2,
    )
    figure.add_trace(
        go.Scatter(
            x=summary["time"],
            y=summary["bottleneck_from_initial"],
            mode="lines+markers",
            name="Bottleneck 距離",
        ),
        row=1,
        col=3,
    )
    figure.update_xaxes(title_text="時刻 t")
    figure.update_yaxes(title_text="距離", row=1, col=1)
    figure.update_yaxes(title_text="存続時間", row=1, col=2)
    figure.update_yaxes(title_text="図間距離", row=1, col=3)
    figure.update_layout(
        margin={"l": 16, "r": 16, "t": 48, "b": 16},
        legend={"orientation": "h", "y": -0.22},
        hovermode="x unified",
    )
    return figure


def energy_flow_history_figure(summary: pd.DataFrame, energy_name: str) -> go.Figure:
    """目的関数、安全余裕、PH 要約を受理更新数に対して描く"""
    # 早期停止時刻が異なる試行も比較できるよう、試行内で再正規化される time は使わない
    figure = make_subplots(
        rows=1,
        cols=4,
        subplot_titles=("エネルギー", "型保存の余裕", "PH の大きさ", "初期図からの距離"),
    )
    figure.add_trace(
        go.Scatter(
            x=summary["accepted_step"],
            y=summary["energy"],
            mode="lines+markers",
            name=energy_name,
        ),
        row=1,
        col=1,
    )
    figure.add_trace(
        go.Scatter(
            x=summary["accepted_step"],
            y=summary["min_nonadjacent_edge_distance"],
            mode="lines+markers",
            name="非隣接辺間距離",
        ),
        row=1,
        col=2,
    )
    figure.add_trace(
        go.Scatter(
            x=summary["accepted_step"],
            y=summary["transition_clearance_lower_bound"],
            mode="lines+markers",
            name="補間の安全下界",
        ),
        row=1,
        col=2,
    )
    figure.add_trace(
        go.Scatter(
            x=summary["accepted_step"],
            y=summary["nonlocal_clearance"],
            mode="lines+markers",
            name="非局所辺間距離（添字差 3 以上）",
        ),
        row=1,
        col=2,
    )
    figure.add_trace(
        go.Scatter(
            x=summary["accepted_step"],
            y=summary["max_persistence"],
            mode="lines+markers",
            name="最大存続時間",
        ),
        row=1,
        col=3,
    )
    figure.add_trace(
        go.Scatter(
            x=summary["accepted_step"],
            y=summary["bottleneck_from_initial"],
            mode="lines+markers",
            name="Bottleneck 距離",
        ),
        row=1,
        col=4,
    )
    figure.add_trace(
        go.Scatter(
            x=summary["accepted_step"],
            y=summary["normalized_persistence_entropy"],
            mode="lines+markers",
            name="正規化エントロピー",
        ),
        row=1,
        col=4,
    )
    figure.add_trace(
        go.Scatter(
            x=summary["accepted_step"],
            y=summary["total_persistence"],
            mode="lines+markers",
            name="総存続時間",
        ),
        row=1,
        col=3,
    )
    figure.update_xaxes(title_text="受理更新数")
    figure.update_yaxes(title_text="E", row=1, col=1)
    figure.update_yaxes(title_text="距離", row=1, col=2)
    figure.update_yaxes(title_text="存続時間", row=1, col=3)
    figure.update_yaxes(title_text="距離 / エントロピー", row=1, col=4)
    figure.update_layout(
        margin={"l": 16, "r": 16, "t": 48, "b": 16},
        legend={"orientation": "h", "y": -0.22},
        hovermode="x unified",
    )
    return figure
