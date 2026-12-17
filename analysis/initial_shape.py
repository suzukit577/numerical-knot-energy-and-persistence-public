"""Define initial shapes, CLI options, native arguments and provenance.

energy_flow_config holds experiment settings and frame_persistence runs PH.
"""

import re
import shutil
from dataclasses import dataclass
from math import gcd
from pathlib import Path

BUILT_IN_CURVES = (
    "unknot",
    "trefoil",
    "figure-eight",
    "cinquefoil",
    "septfoil",
    "torus-3-4",
)
# Keep the historical comparison set. Include the reference circle only on request.
DEFAULT_BUILT_IN_CURVES = ("cinquefoil", "septfoil", "torus-3-4")
LATTICE_KNOTS = ("trefoil", "figure-eight")
GRID_DIAGRAMS = ("5_2", "6_1", "6_2", "6_3")
GRID_DIAGRAM_SOURCE = "https://pypi.org/project/database-knotinfo/2026.12.7/"
LABEL_PATTERN = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*\Z")


@dataclass(frozen=True)
class InitialShape:
    """Bind one input source to an immutable result label."""

    label: str
    curve_name: str | None = None
    lattice_name: str | None = None
    grid_name: str | None = None
    input_path: Path | None = None
    torus_parameters: tuple[int, int] | None = None
    subdivision: int = 1

    def __post_init__(self) -> None:
        # Labels become directory names, so reject empty strings and path separators.
        if not LABEL_PATTERN.fullmatch(self.label):
            raise ValueError("input labels must use letters, digits, '.', '_', or '-'")
        sources = (
            self.curve_name,
            self.lattice_name,
            self.grid_name,
            self.input_path,
            self.torus_parameters,
        )
        if sum(source is not None for source in sources) != 1:
            raise ValueError("each input must select exactly one source")
        if self.curve_name is not None and self.curve_name not in BUILT_IN_CURVES:
            raise ValueError(f"unknown built-in curve: {self.curve_name}")
        if self.lattice_name is not None and self.lattice_name not in LATTICE_KNOTS:
            raise ValueError(f"unknown built-in lattice knot: {self.lattice_name}")
        if self.grid_name is not None and self.grid_name not in GRID_DIAGRAMS:
            raise ValueError(f"unknown built-in grid diagram: {self.grid_name}")
        if self.input_path is not None and not self.input_path.is_file():
            raise ValueError(f"input point file not found: {self.input_path}")
        if self.torus_parameters is not None:
            p, q = self.torus_parameters
            if not (2 <= p <= 32 and 2 <= q <= 32 and gcd(p, q) == 1):
                raise ValueError("torus parameters must be coprime integers in [2, 32]")
        if not 1 <= self.subdivision <= 32:
            raise ValueError("subdivision factor must lie in [1, 32]")
        # Allow subdivision only for polygonal inputs to avoid conflicting curve sample counts.
        if self.subdivision != 1 and self.lattice_name is None and self.grid_name is None:
            raise ValueError("subdivision is available only for lattice and grid inputs")

    @staticmethod
    def _discrete_spec(spec: str, choices: tuple[str, ...], option: str) -> tuple[str, str, int]:
        """Parse the shared discrete input syntax ``[LABEL=]NAME[@FACTOR]``."""
        label, has_label, value = spec.partition("=")
        if not has_label:
            value = label
        name, has_factor, factor_text = value.partition("@")
        try:
            factor = int(factor_text) if has_factor else 1
        except ValueError as error:
            raise ValueError(f"{option} subdivision factor must be an integer") from error
        if not has_label:
            # Include the subdivision in generated labels to distinguish resolutions in one run.
            label = name if factor == 1 else f"{name}-x{factor}"
        if not label or name not in choices:
            raise ValueError(f"{option} must select one of: {', '.join(choices)}")
        return label, name, factor

    @classmethod
    def built_in(cls, name: str) -> "InitialShape":
        """Use the name of the built-in parametrization as the input label."""
        return cls(label=name, curve_name=name)

    @classmethod
    def lattice_from_spec(cls, spec: str) -> "InitialShape":
        """Parse a lattice knot name and optional edge subdivision factor."""
        label, name, factor = cls._discrete_spec(spec, LATTICE_KNOTS, "--lattice")
        return cls(label=label, lattice_name=name, subdivision=factor)

    @classmethod
    def grid_from_spec(cls, spec: str) -> "InitialShape":
        """Parse a grid diagram name and optional edge subdivision factor."""
        label, name, factor = cls._discrete_spec(spec, GRID_DIAGRAMS, "--grid")
        return cls(label=label, grid_name=name, subdivision=factor)

    @classmethod
    def from_spec(cls, spec: str) -> "InitialShape":
        """Validate ``LABEL=PATH`` and build an external vertex input."""
        label, separator, path_text = spec.partition("=")
        if not separator or not path_text:
            raise ValueError("--input must have the form LABEL=PATH")
        return cls(label=label, input_path=Path(path_text).expanduser().resolve())

    @classmethod
    def torus_from_spec(cls, spec: str) -> "InitialShape":
        """Parse ``LABEL=P,Q`` as a single-component torus knot."""
        label, separator, parameter_text = spec.partition("=")
        values = parameter_text.split(",")
        if not separator or len(values) != 2:
            raise ValueError("--torus must have the form LABEL=P,Q")
        try:
            parameters = (int(values[0]), int(values[1]))
        except ValueError as error:
            raise ValueError("torus parameters must be integers") from error
        return cls(label=label, torus_parameters=parameters)

    def native_arguments(self, experiment_dir: Path, point_count: int) -> tuple[list[str], dict]:
        """Return native arguments and input metadata for the results."""
        if self.curve_name is not None:
            return ["curve", self.curve_name, str(point_count)], {
                "kind": "built-in-curve",
                "name": self.curve_name,
            }
        if self.lattice_name is not None:
            mode = "lattice" if self.subdivision == 1 else "lattice-subdivided"
            arguments = [mode, self.lattice_name]
            if self.subdivision != 1:
                arguments.append(str(self.subdivision))
            return arguments, {
                "kind": "built-in-lattice-knot",
                "name": self.lattice_name,
                "subdivision": self.subdivision,
            }
        if self.grid_name is not None:
            mode = "grid" if self.subdivision == 1 else "grid-subdivided"
            arguments = [mode, self.grid_name]
            if self.subdivision != 1:
                arguments.append(str(self.subdivision))
            return arguments, {
                "kind": "grid-diagram",
                "name": self.grid_name,
                "subdivision": self.subdivision,
                "source": GRID_DIAGRAM_SOURCE,
            }
        if self.torus_parameters is not None:
            p, q = self.torus_parameters
            return ["torus", str(p), str(q), str(point_count)], {
                "kind": "torus-curve",
                "p": p,
                "q": q,
            }
        assert self.input_path is not None
        copied_input = experiment_dir / "input-points.txt"
        # Preserve the bytes used by C++ in case the original file changes.
        shutil.copyfile(self.input_path, copied_input)
        return ["points", str(copied_input)], {
            "kind": "point-file",
            "file": copied_input.name,
        }
