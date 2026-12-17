"""Animate a saved energy flow alongside its persistence diagram.

Align trajectory, summary and pair times without rerunning the solver or PH.
"""

from dataclasses import dataclass
from pathlib import Path

import imageio.v2 as imageio
import matplotlib.pyplot as plt
import numpy as np

COLORS = {
    "background": "#08111f",
    "foreground": "#e2e8f0",
    "muted": "#94a3b8",
    "grid": "#253247",
    "energy": "#38bdf8",
    "safety": "#34d399",
    "accent": "#fbbf24",
    "current": "#38bdf8",
    "initial": "#64748b",
}
TERMINATION_LABELS = {
    0: "ENERGY DESCENT",
    1: "STOP · GRADIENT TOLERANCE",
    2: "STOP · ITERATION LIMIT",
    3: "STOP · STEP REJECTED",
    4: "STOP · INVALID GRADIENT",
    5: "STOP · TEMPERATURE FLOOR",
    6: "STOP · INVALID DIRECTION",
}


@dataclass(frozen=True)
class EnergyFlowAnimation:
    """Keep display conventions fixed across all frames of a run."""

    trajectory: np.ndarray
    summaries: np.ndarray
    pairs: np.ndarray
    display_name: str
    energy_label: str

    def render_frames(self) -> list[np.ndarray]:
        """Draw the shape, persistence diagram and energy history at the same saved time."""
        frame_ids = np.unique(self.trajectory["frame"]).astype(int)
        all_points = self._points(self.trajectory)
        lower = np.min(all_points, axis=0)
        upper = np.max(all_points, axis=0)
        center = 0.5 * (lower + upper)
        # Fix the bounding cube so automatic rescaling cannot imitate deformation.
        xyz_limit = 0.58 * float(np.max(upper - lower))
        # Give empty diagrams a default extent so shapes and energy can still be animated.
        pd_limit = 1e-6
        if len(self.pairs):
            pd_limit = 1.05 * max(float(np.max(self.pairs["death_radius"])), pd_limit)
        relative_energy = self.summaries["energy"] / self.summaries["energy"][0]
        energy_padding = max(0.01, 0.12 * float(np.ptp(relative_energy)))
        final_step = int(self.summaries["accepted_step"][-1])
        initial = self.trajectory[self.trajectory["frame"] == frame_ids[0]]
        initial_closed = self._closed_points(initial)

        rendered = []
        for frame_index, frame_id in enumerate(frame_ids):
            rendered.append(
                self._render_frame(
                    frame_id=frame_id,
                    frame_index=frame_index,
                    initial_closed=initial_closed,
                    center=center,
                    xyz_limit=xyz_limit,
                    pd_limit=pd_limit,
                    relative_energy=relative_energy,
                    energy_padding=energy_padding,
                    final_step=final_step,
                )
            )
        return rendered

    def write(self, gif_path: Path, mp4_path: Path) -> None:
        """Encode the README GIF and browser H.264 video from the same image sequence."""
        frames = self.render_frames()
        # Hold both endpoints for readability. Reverse playback would suggest an uncomputed path.
        gif_durations = [3_000] + [250] * max(0, len(frames) - 2) + [2_500]
        imageio.mimsave(
            gif_path,
            frames,
            duration=gif_durations,
            loop=0,
            palettesize=256,
        )
        sequence = [frames[0]] * 12 + frames[1:-1] + [frames[-1]] * 10
        with imageio.get_writer(
            mp4_path, fps=4, codec="libx264", pixelformat="yuv420p", quality=8
        ) as writer:
            for frame in sequence:
                writer.append_data(frame)

    def _render_frame(
        self,
        *,
        frame_id: int,
        frame_index: int,
        initial_closed: np.ndarray,
        center: np.ndarray,
        xyz_limit: float,
        pd_limit: float,
        relative_energy: np.ndarray,
        energy_padding: float,
        final_step: int,
    ) -> np.ndarray:
        """Place one frame and its diagnostics in a fixed layout."""
        current = self.trajectory[self.trajectory["frame"] == frame_id]
        current_pairs = self.pairs[self.pairs["frame"] == frame_id]
        summary = self.summaries[self.summaries["frame"] == frame_id][0]
        figure = plt.figure(figsize=(12.8, 7.2), dpi=100, facecolor=COLORS["background"])
        layout = figure.add_gridspec(
            2,
            2,
            left=0.035,
            right=0.97,
            top=0.72,
            bottom=0.08,
            width_ratios=(1.42, 1.0),
            height_ratios=(1.0, 0.34),
            hspace=0.48,
            wspace=0.12,
        )
        shape_axis = figure.add_subplot(layout[:, 0], projection="3d")
        diagram_axis = figure.add_subplot(layout[0, 1])
        energy_axis = figure.add_subplot(layout[1, 1])

        self._draw_header(figure, summary, len(current), final_step)
        self._draw_shape(
            shape_axis,
            current,
            initial_closed,
            center,
            xyz_limit,
        )
        self._draw_diagram(diagram_axis, current_pairs, pd_limit)
        self._draw_energy(
            energy_axis,
            summary,
            frame_index,
            relative_energy,
            energy_padding,
            final_step,
        )

        figure.canvas.draw()
        image = np.asarray(figure.canvas.buffer_rgba())[..., :3].copy()
        plt.close(figure)
        return image

    def _draw_header(
        self, figure: plt.Figure, summary: np.void, polygon_size: int, final_step: int
    ) -> None:
        """Show settings and current values above the plots to preserve plotting space."""
        figure.text(
            0.04,
            0.945,
            f"{self.energy_label.upper()} × POINT-CLOUD PERSISTENCE",
            color=COLORS["accent"],
            fontsize=11,
            weight="bold",
        )
        figure.text(
            0.04,
            0.895,
            f"{self.display_name}  ·  {polygon_size} vertices  ·  H1 = loops in the point cloud",
            color=COLORS["foreground"],
            fontsize=17,
            weight="bold",
        )
        figure.text(
            0.96,
            0.905,
            f"ACCEPTED STEP {int(summary['accepted_step']):02d} / {final_step:02d}",
            color=COLORS["foreground"],
            fontsize=11,
            ha="right",
            weight="bold",
        )
        accepted_step = int(summary["accepted_step"])
        termination_code = int(summary["termination_code"])
        phase = (
            "INITIAL STATE"
            if accepted_step == 0 and termination_code == 0
            else TERMINATION_LABELS.get(termination_code, "STOP · UNKNOWN STATUS")
        )
        figure.text(
            0.96,
            0.872,
            phase,
            color=COLORS["accent"] if termination_code else COLORS["muted"],
            fontsize=8,
            ha="right",
            weight="bold",
        )
        self._add_metric(
            figure,
            0.04,
            "ENERGY · NOW / START",
            (
                f"{self._energy_value(float(summary['energy']))} / "
                f"{self._energy_value(float(self.summaries['energy'][0]))}"
            ),
        )
        energy_drop = 100.0 * (1.0 - float(summary["energy"]) / float(self.summaries["energy"][0]))
        self._add_metric(
            figure, 0.32, "ENERGY DROP FROM START", f"{energy_drop:.2f}%", COLORS["energy"]
        )
        self._add_metric(
            figure,
            0.54,
            "PH SHIFT FROM START",
            f"{float(summary['bottleneck_from_initial']):.5f}",
            COLORS["accent"],
        )
        self._add_metric(
            figure,
            0.75,
            "NO-CROSSING MARGIN",
            self._metric_value(float(summary["transition_clearance_lower_bound"])),
            COLORS["safety"],
        )

    def _draw_shape(
        self,
        axis: plt.Axes,
        current: np.ndarray,
        initial_closed: np.ndarray,
        center: np.ndarray,
        xyz_limit: float,
    ) -> None:
        """Overlay the initial shape on the current shape from the same viewpoint."""
        closed = self._closed_points(current)
        # Distinguish the two shapes by line style without encoding a second quantity in color.
        axis.plot(
            closed[:, 0],
            closed[:, 1],
            closed[:, 2],
            color=COLORS["current"],
            linewidth=4.5,
        )
        axis.scatter(
            current["x"],
            current["y"],
            current["z"],
            color=COLORS["current"],
            s=16,
            edgecolors="#f8fafc",
            linewidths=0.35,
            depthshade=False,
        )
        # Draw dashes on top so the baseline remains visible even in frame zero.
        axis.plot(
            initial_closed[:, 0],
            initial_closed[:, 1],
            initial_closed[:, 2],
            color=COLORS["initial"],
            linestyle=(0, (4, 4)),
            linewidth=1.6,
            alpha=0.95,
        )
        axis.set(
            xlim=(center[0] - xyz_limit, center[0] + xyz_limit),
            ylim=(center[1] - xyz_limit, center[1] + xyz_limit),
            zlim=(center[2] - xyz_limit, center[2] + xyz_limit),
        )
        # Fix the camera and use orthographic projection to exclude perspective effects.
        axis.set_box_aspect((1, 1, 1), zoom=1.42)
        axis.set_proj_type("ortho")
        axis.view_init(elev=25, azim=38)
        axis.set_axis_off()
        axis.set_facecolor(COLORS["background"])
        axis.text2D(
            0.03,
            0.96,
            "SHAPE  ·  blue solid = now  ·  gray dashed = start",
            transform=axis.transAxes,
            color=COLORS["muted"],
            fontsize=9,
            weight="bold",
        )

    @staticmethod
    def _draw_diagram(axis: plt.Axes, current_pairs: np.ndarray, pd_limit: float) -> None:
        """Display the current finite degree-one birth–death pairs."""
        EnergyFlowAnimation._style_axis(axis)
        axis.plot([0, pd_limit], [0, pd_limit], color=COLORS["muted"], linewidth=1, alpha=0.65)
        if len(current_pairs):
            axis.scatter(
                current_pairs["birth_radius"],
                current_pairs["death_radius"],
                color=COLORS["accent"],
                s=30,
                edgecolors="#f8fafc",
                linewidths=0.35,
            )
        axis.set(
            xlim=(0, pd_limit),
            ylim=(0, pd_limit),
            xlabel="birth radius  r",
            ylabel="death radius  r",
            aspect="equal",
        )
        axis.set_title(
            "POINT-CLOUD LOOPS (H1)\neach dot = one loop · farther above line = longer-lived",
            color=COLORS["foreground"],
            fontsize=9,
            loc="left",
            pad=9,
        )

    def _draw_energy(
        self,
        axis: plt.Axes,
        summary: np.void,
        frame_index: int,
        relative_energy: np.ndarray,
        energy_padding: float,
        final_step: int,
    ) -> None:
        """Show the full history faintly and highlight descent through the current time."""
        self._style_axis(axis)
        axis.plot(
            self.summaries["accepted_step"], relative_energy, color=COLORS["grid"], linewidth=2.2
        )
        axis.plot(
            self.summaries["accepted_step"][: frame_index + 1],
            relative_energy[: frame_index + 1],
            color=COLORS["energy"],
            linewidth=2.8,
        )
        axis.scatter(
            [summary["accepted_step"]],
            [float(summary["energy"]) / float(self.summaries["energy"][0])],
            color=COLORS["accent"],
            edgecolors=COLORS["foreground"],
            linewidths=0.8,
            s=42,
            zorder=3,
        )
        axis.set(
            xlim=(0, final_step),
            ylim=(float(np.min(relative_energy)) - energy_padding, 1.0 + energy_padding),
            xlabel="accepted step",
            ylabel="E / E0",
        )
        axis.set_title(
            "ENERGY RELATIVE TO START (start = 1.0)",
            color=COLORS["foreground"],
            fontsize=9,
            loc="left",
            pad=7,
        )
        axis.set_xticks([0, final_step // 2, final_step])
        axis.set_yticks([float(np.min(relative_energy)), 1.0])

    @staticmethod
    def _points(rows: np.ndarray) -> np.ndarray:
        """Convert structured coordinate columns to a matrix for Matplotlib."""
        return np.column_stack((rows["x"], rows["y"], rows["z"]))

    @staticmethod
    def _closed_points(rows: np.ndarray) -> np.ndarray:
        """Repeat the first vertex to display the closing edge."""
        points = EnergyFlowAnimation._points(rows)
        return np.vstack((points, points[0]))

    @staticmethod
    def _style_axis(axis: plt.Axes) -> None:
        """Keep ticks and values legible against the dark background."""
        axis.set_facecolor(COLORS["background"])
        axis.tick_params(colors=COLORS["muted"], labelsize=9)
        axis.xaxis.label.set_color(COLORS["muted"])
        axis.yaxis.label.set_color(COLORS["muted"])
        for spine in axis.spines.values():
            spine.set_color(COLORS["grid"])
        axis.grid(color=COLORS["grid"], linewidth=0.7, alpha=0.6)

    @staticmethod
    def _add_metric(
        figure: plt.Figure,
        x: float,
        label: str,
        value: str,
        color: str = COLORS["foreground"],
    ) -> None:
        """Give the top diagnostics equal visual weight."""
        figure.text(x, 0.835, label, color=COLORS["muted"], fontsize=8, weight="bold")
        figure.text(x, 0.785, value, color=color, fontsize=15, weight="bold")

    @staticmethod
    def _metric_value(value: float) -> str:
        """Keep small positive bounds distinct from zero while formatting ordinary values compactly."""
        if value != 0.0 and abs(value) < 1e-4:
            return f"{value:.2e}"
        return f"{value:.5f}"

    @staticmethod
    def _energy_value(value: float) -> str:
        """Use scientific notation for large energies to fit the header."""
        if abs(value) >= 1e5:
            return f"{value:.4e}"
        return f"{value:.4f}"
