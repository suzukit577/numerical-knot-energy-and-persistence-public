"""Present the evolution of knots and PH under monitored deformations.

This module arranges the views and explains the results. Other modules load data and build plots.
"""

from presentation import Page
from data_access import DeformationData
from deformation_figures import synchronized_deformation_figure
from history_figures import deformation_history_figure, energy_flow_history_figure


def _experiment_selector(data: DeformationData, label: str, key: str, page: Page) -> str:
    """Choose an experiment listed in results.json."""
    display_names = {
        "trefoil": "Trefoil",
        "figure-eight": "Figure-eight",
        "cinquefoil": "Cinquefoil",
        "septfoil": "Septfoil",
        "torus-3-4": "Torus knot T(3,4)",
    }
    return page.select(
        label,
        data.experiment_labels,
        key=key,
        format_func=lambda value: display_names.get(value, value),
    )


def render_knot_deformation(data: DeformationData, page: Page) -> None:
    """Show an invertible deformation that preserves knot type by construction."""
    page.heading("Invertible linear deformation")
    experiment = _experiment_selector(data, "Knot", "deformation-knot", page)
    trajectory = data.trajectory(experiment)
    summary = data.summary(experiment)
    pairs = data.pairs(experiment)
    with page.details("Frame metrics and birth–death pairs"):
        page.table(summary)
        page.table(pairs)
    page.metric("Vertices", f"{data.results['point_count']}")
    page.metric("Frames", f"{data.results['frame_count']}")
    page.metric("Minimum edge clearance", f"{summary['min_nonadjacent_edge_distance'].min():.6f}")
    page.metric("Minimum determinant", f"{summary['ambient_determinant'].min():.3e}")
    page.notice(
        "The linear map has positive determinant throughout, so the knot retains its initial type.",
        tone="success",
    )
    page.figure(
        synchronized_deformation_figure(trajectory, pairs, summary),
    )
    page.figure(deformation_history_figure(summary))
    page.text(
        "The distance between nonadjacent edges measures the margin against self-intersection. "
        "Invertibility of the map establishes preservation of knot type independently of that distance. "
        "The initial knot type has not been independently verified."
    )


def render_knot_energy_flow(data: DeformationData, page: Page) -> None:
    """Display energy descent, numerical checks and persistence metrics."""
    energy_model = str(data.results.get("energy_model", "scholtes"))
    energy_names = {"scholtes": "Scholtes’ discrete Möbius", "fukuhara": "Fukuhara-type"}
    energy_name = energy_names.get(energy_model, energy_model)
    page.heading(f"{energy_name} energy descent")
    experiment = _experiment_selector(data, "Initial shape", "energy-flow-knot", page)
    trajectory = data.trajectory(experiment)
    summary = data.summary(experiment)
    pairs = data.pairs(experiment)
    with page.details("Frame metrics and birth–death pairs"):
        page.table(summary)
        page.table(pairs)
    page.metric(
        "Energy",
        f"{summary['energy'].iloc[-1]:.6g}",
        delta=f"{summary['energy'].iloc[-1] - summary['energy'].iloc[0]:.6g}",
    )
    page.metric(
        "Minimum edge clearance",
        f"{summary['min_nonadjacent_edge_distance'].min():.6f}",
    )
    page.metric(
        "Nonlocal clearance",
        f"{summary['nonlocal_clearance'].min():.6f}",
    )
    page.metric(
        "Path clearance bound",
        f"{summary['transition_clearance_lower_bound'].min():.6f}",
    )
    page.metric("Maximum edge length error", f"{summary['max_edge_error'].max():.3e}")
    page.metric("Final bottleneck distance", f"{summary['bottleneck_from_initial'].iloc[-1]:.6f}")
    # State the floating-point test next to the plot so readers can assess its limits.
    page.notice(
        "Each accepted step satisfies c − 2d > 0 in floating-point arithmetic. Here c is the minimum distance between nonadjacent edges before the step and d is the largest vertex displacement."
    )
    page.figure(
        synchronized_deformation_figure(trajectory, pairs, summary),
    )
    page.figure(
        energy_flow_history_figure(summary, f"{energy_name} energy"),
    )
    page.text(
        f"The equilateral polygon has unit length. The exponent for {energy_name} energy is a = {data.results['exponent']:g}. "
        "When several steps separate saved frames, the plot shows the minimum clearance bound over those steps. "
        f"The closest edges at the final frame are {int(summary['min_clearance_edge_i'].iloc[-1])} and"
        f" {int(summary['min_clearance_edge_j'].iloc[-1])}. Their cyclic index separation is"
        f" {int(summary['min_clearance_index_separation'].iloc[-1])}."
        f" The solver rejected {int(summary['rejected_by_retraction'].iloc[-1])} trials during retraction, "
        f"{int(summary['rejected_by_guard'].iloc[-1])} at the crossing check and "
        f"{int(summary['rejected_by_energy'].iloc[-1])} at the energy check. "
        "The checks use double precision. The initial knot type has not been independently verified."
    )
