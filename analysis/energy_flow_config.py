"""Define model metadata and validated energy flow settings.

frame_persistence runs PH and initial_shape interprets the input.
"""

from dataclasses import dataclass
from math import isfinite
from pathlib import Path

# Keep CLI choices and names passed to C++ in sync.
ENERGY_MODELS = ("scholtes", "fukuhara")
OPTIMIZERS = (
    "gradient-descent",
    "fixed-step",
    "conjugate-gradient",
    "simulated-annealing",
)
# These keys match C++ OptimizationStatus and CSV codes. Update them together.
TERMINATION_REASONS = {
    0: "running",
    1: "gradient_tolerance",
    2: "maximum_iterations",
    3: "step_rejected",
    4: "invalid_gradient",
    5: "temperature_floor",
    6: "invalid_direction",
}
# Include references in results.json so a standalone run retains the model sources.
ENERGY_REFERENCES = {
    "scholtes": (
        "Sebastian Scholtes, Discrete Möbius Energy (2014), Eq. (2), doi:10.1142/S021821651450045X"
    ),
    "fukuhara": "Shinji Fukuhara, Energy of a Knot (1988)",
}


@dataclass(frozen=True)
class EnergyFlowConfig:
    """Share validated settings between C++ deformation and PH computation."""

    output_dir: Path
    point_count: int
    frame_count: int
    steps_per_frame: int
    energy_model: str
    exponent: float
    gradient_tolerance: float = 1e-8
    relative_gradient_tolerance: float = 0.0
    persistence_point_count: int | None = None
    optimizer: str = "gradient-descent"
    fixed_step_size: float = 1e-5
    random_seed: int = 20241009
    initial_temperature: float = 1.0
    initial_temperature_scale: float = 0.0
    cooling_rate: float = 0.995
    minimum_temperature: float = 1e-8
    annealing_displacement_fraction: float = 0.02

    def __post_init__(self) -> None:
        # Match the native CLI bounds and reject invalid settings before writing output.
        if not 16 <= self.point_count <= 2_000:
            raise ValueError("--points must lie in [16, 2000]")
        if not 2 <= self.frame_count <= 10_000:
            raise ValueError("--frames must lie in [2, 10000]")
        if not 1 <= self.steps_per_frame <= 10_000:
            raise ValueError("--steps-per-frame must lie in [1, 10000]")
        if self.energy_model not in ENERGY_MODELS:
            raise ValueError(f"unknown energy model: {self.energy_model}")
        if not 0.0 < self.exponent <= 64.0:
            raise ValueError("--exponent must lie in (0, 64]")
        if self.energy_model == "scholtes" and self.exponent != 2.0:
            # Scholtes’ discrete Möbius energy has a fixed exponent.
            raise ValueError("Scholtes energy requires --exponent 2")
        if not 0.0 < self.gradient_tolerance <= 1.0:
            raise ValueError("--gradient-tolerance must lie in (0, 1]")
        if not 0.0 <= self.relative_gradient_tolerance <= 1.0:
            raise ValueError("--relative-gradient-tolerance must lie in [0, 1]")
        if self.persistence_point_count is not None and not (
            16 <= self.persistence_point_count <= 2_000
        ):
            # Validate polygon resolution and PH sample count independently.
            raise ValueError("--ph-points must lie in [16, 2000]")
        if self.optimizer not in OPTIMIZERS:
            raise ValueError(f"unknown optimizer: {self.optimizer}")
        if not 0.0 < self.fixed_step_size <= 64.0:
            raise ValueError("--fixed-step-size must lie in (0, 64]")
        if (
            isinstance(self.random_seed, bool)
            or not isinstance(self.random_seed, int)
            or not 0 <= self.random_seed <= 2**64 - 1
        ):
            # Although bool subclasses int, accepting True or False would hide a seed error.
            raise ValueError("--random-seed must lie in [0, 2^64 - 1]")
        if not isfinite(self.initial_temperature) or not 0.0 < self.initial_temperature:
            raise ValueError("--initial-temperature must be finite and positive")
        if not isfinite(self.initial_temperature_scale) or self.initial_temperature_scale < 0.0:
            raise ValueError("--initial-temperature-scale must be finite and nonnegative")
        if not 0.0 < self.cooling_rate <= 1.0:
            raise ValueError("--cooling-rate must lie in (0, 1]")
        if not isfinite(self.minimum_temperature) or not (
            0.0 < self.minimum_temperature < self.initial_temperature
        ):
            raise ValueError("--minimum-temperature must lie below --initial-temperature")
        if not 0.0 < self.annealing_displacement_fraction <= 1.0:
            raise ValueError("--annealing-displacement-fraction must lie in (0, 1]")

    @property
    def resolved_output_dir(self) -> Path:
        return self.output_dir.resolve()

    @property
    def maximum_iterations(self) -> int:
        """Return the maximum number of trials in the absence of early termination."""
        # Count all proposals, including rejections.
        return (self.frame_count - 1) * self.steps_per_frame
