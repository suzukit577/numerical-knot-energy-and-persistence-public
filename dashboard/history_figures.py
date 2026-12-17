"""Plot geometry, energy and persistence histories from saved summaries.

Use only the per-frame summary columns. The synchronized animation has its own module.
"""

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots


def deformation_history_figure(summary: pd.DataFrame) -> go.Figure:
    """Plot clearance and PH summaries for the invertible map."""
    figure = make_subplots(
        rows=1,
        cols=3,
        subplot_titles=("Clearance", "Persistence", "Distance from start"),
    )
    figure.add_trace(
        go.Scatter(
            x=summary["time"],
            y=summary["min_nonadjacent_edge_distance"],
            mode="lines+markers",
            name="Nonadjacent edge clearance",
        ),
        row=1,
        col=1,
    )
    figure.add_trace(
        go.Scatter(
            x=summary["time"],
            y=summary["max_persistence"],
            mode="lines+markers",
            name="Longest lifetime",
        ),
        row=1,
        col=2,
    )
    figure.add_trace(
        go.Scatter(
            x=summary["time"],
            y=summary["total_persistence"],
            mode="lines+markers",
            name="Total persistence",
        ),
        row=1,
        col=2,
    )
    figure.add_trace(
        go.Scatter(
            x=summary["time"],
            y=summary["bottleneck_from_initial"],
            mode="lines+markers",
            name="Bottleneck distance",
        ),
        row=1,
        col=3,
    )
    figure.update_xaxes(title_text="Time t")
    figure.update_yaxes(title_text="Distance", row=1, col=1)
    figure.update_yaxes(title_text="Lifetime", row=1, col=2)
    figure.update_yaxes(title_text="Diagram distance", row=1, col=3)
    figure.update_layout(
        margin={"l": 16, "r": 16, "t": 48, "b": 16},
        legend={"orientation": "h", "y": -0.22},
        hovermode="x unified",
    )
    return figure


def energy_flow_history_figure(summary: pd.DataFrame, energy_name: str) -> go.Figure:
    """Plot the objective, clearance and PH against the number of accepted steps."""
    # Time is normalized per run, which would obscure differences in stopping times.
    figure = make_subplots(
        rows=1,
        cols=4,
        subplot_titles=("Energy", "Clearance", "Persistence", "Change from start"),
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
            name="Nonadjacent edge clearance",
        ),
        row=1,
        col=2,
    )
    figure.add_trace(
        go.Scatter(
            x=summary["accepted_step"],
            y=summary["transition_clearance_lower_bound"],
            mode="lines+markers",
            name="Path clearance bound",
        ),
        row=1,
        col=2,
    )
    figure.add_trace(
        go.Scatter(
            x=summary["accepted_step"],
            y=summary["nonlocal_clearance"],
            mode="lines+markers",
            name="Nonlocal clearance (index gap ≥ 3)",
        ),
        row=1,
        col=2,
    )
    figure.add_trace(
        go.Scatter(
            x=summary["accepted_step"],
            y=summary["max_persistence"],
            mode="lines+markers",
            name="Longest lifetime",
        ),
        row=1,
        col=3,
    )
    figure.add_trace(
        go.Scatter(
            x=summary["accepted_step"],
            y=summary["bottleneck_from_initial"],
            mode="lines+markers",
            name="Bottleneck distance",
        ),
        row=1,
        col=4,
    )
    figure.add_trace(
        go.Scatter(
            x=summary["accepted_step"],
            y=summary["normalized_persistence_entropy"],
            mode="lines+markers",
            name="Normalized entropy",
        ),
        row=1,
        col=4,
    )
    figure.add_trace(
        go.Scatter(
            x=summary["accepted_step"],
            y=summary["total_persistence"],
            mode="lines+markers",
            name="Total persistence",
        ),
        row=1,
        col=3,
    )
    figure.update_xaxes(title_text="Accepted steps")
    figure.update_yaxes(title_text="E", row=1, col=1)
    figure.update_yaxes(title_text="Distance", row=1, col=2)
    figure.update_yaxes(title_text="Lifetime", row=1, col=3)
    figure.update_yaxes(title_text="Distance / entropy", row=1, col=4)
    figure.update_layout(
        margin={"l": 16, "r": 16, "t": 48, "b": 16},
        legend={"orientation": "h", "y": -0.22},
        hovermode="x unified",
    )
    return figure
