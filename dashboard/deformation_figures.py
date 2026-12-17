"""保存済みの多角形と PH 図を、同じフレーム番号で同期表示する

データ読込と時系列要約は別モジュールへ残し、Plotly のアニメーション状態の構築に絞る
"""

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from common_figures import closed_polygon
from plotly.subplots import make_subplots


def synchronized_deformation_figure(
    trajectory: pd.DataFrame,
    pairs: pd.DataFrame,
    summary: pd.DataFrame,
) -> go.Figure:
    """ラベル付き多角形フレームと点群の 1 次 PH 図を同期する"""
    frame_ids = summary["frame"].astype(int).tolist()
    # Plotly がフレームごとに尺度を変えないよう表示範囲を固定し、幾何と PH の変化を
    # 時刻間で比較可能にする
    coordinate_bound = float(np.max(np.abs(trajectory[["x", "y", "z"]].to_numpy()))) * 1.08
    persistence_bound = (
        float(
            max(
                pairs["death_radius"].max() if not pairs.empty else 0.0,
                pairs["birth_radius"].max() if not pairs.empty else 0.0,
                0.01,
            )
        )
        * 1.05
    )

    def frame_traces(frame_id: int) -> tuple[go.Scatter3d, go.Scatter]:
        current = trajectory[trajectory["frame"] == frame_id].sort_values("vertex")
        x, y, z = closed_polygon(current)
        current_pairs = pairs[pairs["frame"] == frame_id]
        return (
            go.Scatter3d(
                x=x,
                y=y,
                z=z,
                mode="lines+markers",
                name="折れ線",
                line={"width": 7, "color": "#3568b8"},
                marker={"size": 3, "color": "#17355f"},
            ),
            go.Scatter(
                x=current_pairs["birth_radius"],
                y=current_pairs["death_radius"],
                mode="markers",
                name="H₁",
                marker={
                    "size": 7,
                    "color": current_pairs["persistence"],
                    "colorscale": "Viridis",
                    "cmin": 0,
                    # 全体で一つの範囲を使い、表示フレームが変わっただけで同じ
                    # 存続時間の色が変化するのを防ぐ
                    "cmax": float(pairs["persistence"].max()) if not pairs.empty else 1,
                    "showscale": False,
                },
                customdata=current_pairs[["persistence"]],
                hovertemplate=(
                    "生成=%{x:.6f}<br>消滅=%{y:.6f}<br>存続=%{customdata[0]:.6f}<extra></extra>"
                ),
            ),
        )

    def state_title(state: pd.Series) -> str:
        if "energy" in state.index:
            return (
                f"t = {state['time']:.2f}　E = {state['energy']:.6g}　"
                f"安全下界 = {state['transition_clearance_lower_bound']:.6f}"
            )
        return (
            f"t = {state['time']:.2f}　"
            f"非隣接辺間距離 = {state['min_nonadjacent_edge_distance']:.6f}"
        )

    initial_knot, initial_pairs = frame_traces(frame_ids[0])
    figure = make_subplots(
        rows=1,
        cols=2,
        specs=[[{"type": "scene"}, {"type": "xy"}]],
        column_widths=[0.56, 0.44],
        horizontal_spacing=0.06,
        subplot_titles=("変形", "同じ時刻の 1 次パーシステンス図"),
    )
    figure.add_trace(initial_knot, row=1, col=1)
    figure.add_trace(initial_pairs, row=1, col=2)
    figure.add_trace(
        go.Scatter(
            x=[0, persistence_bound],
            y=[0, persistence_bound],
            mode="lines",
            line={"color": "gray", "dash": "dot", "width": 1},
            name="対角線",
            hoverinfo="skip",
        ),
        row=1,
        col=2,
    )

    animation_frames = []
    for frame_id in frame_ids:
        knot_trace, pair_trace = frame_traces(frame_id)
        state = summary.loc[summary["frame"] == frame_id].iloc[0]
        animation_frames.append(
            go.Frame(
                # 科学計算データの系列だけを更新し、対角線の基準表示は固定する
                name=str(frame_id),
                data=[knot_trace, pair_trace],
                traces=[0, 1],
                layout=go.Layout(title_text=state_title(state)),
            )
        )
    figure.frames = animation_frames
    figure.update_layout(
        title=state_title(summary.iloc[0]),
        scene={
            "xaxis": {"title": "x", "range": [-coordinate_bound, coordinate_bound]},
            "yaxis": {"title": "y", "range": [-coordinate_bound, coordinate_bound]},
            "zaxis": {"title": "z", "range": [-coordinate_bound, coordinate_bound]},
            "aspectmode": "cube",
        },
        xaxis={"title": "生成半径", "range": [0, persistence_bound]},
        yaxis={
            "title": "消滅半径",
            "range": [0, persistence_bound],
            "scaleanchor": "x",
            "scaleratio": 1,
        },
        height=590,
        showlegend=False,
        margin={"l": 12, "r": 12, "t": 72, "b": 80},
        updatemenus=[
            {
                "type": "buttons",
                "direction": "left",
                "x": 0.0,
                "y": -0.12,
                "buttons": [
                    {
                        "label": "再生",
                        "method": "animate",
                        "args": [
                            None,
                            {
                                "frame": {"duration": 350, "redraw": True},
                                "transition": {"duration": 0},
                                "fromcurrent": True,
                            },
                        ],
                    }
                ],
            }
        ],
        sliders=[
            {
                "active": 0,
                "x": 0.12,
                "len": 0.86,
                "y": -0.12,
                "currentvalue": {"prefix": "時刻 t: "},
                "steps": [
                    {
                        "label": f"{summary.loc[summary['frame'] == frame_id, 'time'].iloc[0]:.2f}",
                        "method": "animate",
                        "args": [
                            [str(frame_id)],
                            {
                                "mode": "immediate",
                                "frame": {"duration": 0, "redraw": True},
                                "transition": {"duration": 0},
                            },
                        ],
                    }
                    for frame_id in frame_ids
                ],
            }
        ],
    )
    return figure
