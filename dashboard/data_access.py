"""Load saved experiment data into DataFrames for the views.

Read only the runs declared in ``results.json``. Never scan directories or rerun a computation.
"""

import json
from dataclasses import dataclass
from pathlib import Path

import pandas as pd


@dataclass(frozen=True)
class DeformationData:
    """Read the format shared by linear deformation and energy descent."""

    root: Path
    results: dict

    @classmethod
    def load(cls, root: Path) -> "DeformationData":
        """Load a single dataset from its results.json manifest."""
        resolved = root.expanduser().resolve()
        results_path = data_file(resolved, "results.json")
        if not results_path.is_file():
            raise FileNotFoundError(f"Missing deformation data at {results_path}")
        # Show only experiments listed in results.json. Scanning other directories
        # could expose local data outside the selected dataset.
        return cls(resolved, read_results(results_path))

    def trajectory(self, label: str) -> pd.DataFrame:
        """Return the positions of all vertices over time."""
        return pd.read_csv(data_file(self.root, label, "trajectory.csv"))

    @property
    def experiment_labels(self) -> list[str]:
        """List available experiments in the order given by results.json."""
        return [str(entry["knot"]) for entry in self.results["knots"]]

    def summary(self, label: str) -> pd.DataFrame:
        """Return geometry and PH summaries for each frame."""
        return pd.read_csv(data_file(self.root, label, "summary.csv"))

    def pairs(self, label: str) -> pd.DataFrame:
        """Return finite degree-one pairs with frame numbers."""
        return pd.read_csv(data_file(self.root, label, "pairs.csv"))


def data_file(root: Path, *parts: str) -> Path:
    """Resolve symlinks and reject paths outside the configured root."""
    candidate = root.joinpath(*parts).resolve()
    if not candidate.is_relative_to(root.resolve()):
        raise ValueError("The data file points outside the configured directory.")
    return candidate


def read_results(path: Path) -> dict:
    """Check the JSON syntax and top-level type before building a view."""
    results = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(results, dict):
        raise ValueError("results.json must contain a JSON object.")
    return results
