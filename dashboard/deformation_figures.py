"""Show each saved polygon alongside the persistence diagram for the same frame.

Build the Plotly animation here. Separate modules load the data and summarize the time series.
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
    """Synchronize labeled polygon frames with degree-one point-cloud diagrams."""
    frame_ids = summary["frame"].astype(int).tolist()
    # Keep axis limits fixed across frames so changes in scale cannot mask
    # changes in geometry or persistence.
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
                name="Polygon",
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
                    # Use one color scale throughout so a given lifetime has the same
                    # color in every frame.
                    "cmax": float(pairs["persistence"].max()) if not pairs.empty else 1,
                    "showscale": False,
                },
                customdata=current_pairs[["persistence"]],
                hovertemplate=(
                    "Birth=%{x:.6f}<br>Death=%{y:.6f}<br>Lifetime=%{customdata[0]:.6f}<extra></extra>"
                ),
            ),
        )

    def state_title(state: pd.Series) -> str:
        if "energy" in state.index:
            return (
                f"t = {state['time']:.2f}　E = {state['energy']:.6g}　"
                f"Clearance bound = {state['transition_clearance_lower_bound']:.6f}"
            )
        return (
            f"t = {state['time']:.2f}　"
            f"Edge clearance = {state['min_nonadjacent_edge_distance']:.6f}"
        )

    initial_knot, initial_pairs = frame_traces(frame_ids[0])
    figure = make_subplots(
        rows=1,
        cols=2,
        specs=[[{"type": "scene"}, {"type": "xy"}]],
        column_widths=[0.56, 0.44],
        horizontal_spacing=0.06,
        subplot_titles=("Deformation", "Persistence diagram (H1)"),
    )
    figure.add_trace(initial_knot, row=1, col=1)
    figure.add_trace(initial_pairs, row=1, col=2)
    figure.add_trace(
        go.Scatter(
            x=[0, persistence_bound],
            y=[0, persistence_bound],
            mode="lines",
            line={"color": "gray", "dash": "dot", "width": 1},
            name="Diagonal",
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
                # Update only the data traces. Keep the reference diagonal fixed.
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
        xaxis={"title": "Birth radius", "range": [0, persistence_bound]},
        yaxis={
            "title": "Death radius",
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
                        "label": "Play",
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
                "currentvalue": {"prefix": "Time t: "},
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
