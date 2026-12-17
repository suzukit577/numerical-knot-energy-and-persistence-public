"""Define shared CSV layouts and serialization for deformation experiments.

Handle empty tables and column order independently of the scientific definitions.
"""

import csv
from pathlib import Path

import numpy as np

PAIR_FIELDNAMES = (
    "frame",
    "time",
    "birth_radius",
    "death_radius",
    "persistence",
)


def read_pairs(path: Path) -> np.ndarray:
    """Read finite pairs with shape (0, 2) for an empty table."""
    with path.open(encoding="utf-8", newline="") as source:
        rows = list(csv.DictReader(source))
    # Keep two columns so callers can compute lifetimes uniformly
    # even in frames without finite pairs.
    if not rows:
        return np.empty((0, 2))
    return np.array([[float(row["birth_radius"]), float(row["death_radius"])] for row in rows])


def write_rows(path: Path, rows: list[dict]) -> None:
    """Write dictionaries with a shared schema in a stable column order."""
    if not rows:
        raise ValueError("write_rows requires at least one row")
    # Python preserves insertion order, so the first row defines both the header
    # and the data layout without a second column list.
    _write_rows(path, rows, tuple(rows[0]))


def write_pair_rows(path: Path, rows: list[dict]) -> None:
    """Write the fixed pairs.csv header even when no frame has finite pairs."""
    _write_rows(path, rows, PAIR_FIELDNAMES)


def _write_rows(path: Path, rows: list[dict], fieldnames: tuple[str, ...]) -> None:
    """Write CSV using the caller's column order."""
    with path.open("w", encoding="utf-8", newline="") as output:
        # Use LF so bundled examples have the same line endings on all platforms.
        writer = csv.DictWriter(output, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
