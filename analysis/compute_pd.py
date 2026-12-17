#!/usr/bin/env python3
"""Compute degree-one PH for one point cloud using HomCloud's unweighted alpha filtration.

Handle point files and PH artifacts here. Callers schedule frames and aggregate metrics.
"""

import argparse
import hashlib
import json
import os
import platform
from importlib.metadata import version
from io import BytesIO
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
# Choose local caches before importing HomCloud and Matplotlib to keep the analysis
# reproducible without falling back to user-wide state.
os.environ.setdefault("MPLCONFIGDIR", str(PROJECT_ROOT / ".cache/matplotlib"))
os.environ.setdefault("XDG_CACHE_HOME", str(PROJECT_ROOT / ".cache"))

import homcloud.interface as hc
import numpy as np


def finite_off_diagonal_pairs(raw_pairs: np.ndarray) -> tuple[np.ndarray, int]:
    """Return finite pairs after removing diagonal pairs within roundoff."""
    if raw_pairs.size == 0:
        return np.empty((0, 2), dtype=np.float64), 0
    pairs = np.asarray(raw_pairs, dtype=np.float64).reshape((-1, 2))
    if not np.isfinite(pairs).all() or not (pairs >= 0.0).all():
        raise ValueError("Persistence pairs must contain finite nonnegative radii.")
    lifetimes = pairs[:, 1] - pairs[:, 0]
    scale = np.maximum(1.0, np.max(np.abs(pairs), axis=1))
    # Lattice ties can give theoretically zero lifetimes a negative value of a few ulps.
    # Treat them as diagonal points of infinite multiplicity without perturbing the input.
    diagonal_tolerance = 64.0 * np.finfo(np.float64).eps * scale
    if (lifetimes < -diagonal_tolerance).any():
        raise ValueError("A persistence pair has a negative lifetime beyond roundoff.")
    keep = lifetimes > diagonal_tolerance
    return pairs[keep], int(np.count_nonzero(~keep))


def intrinsic_coordinates(points: np.ndarray) -> tuple[np.ndarray, int, str]:
    """Return isometric affine-hull coordinates, dimension and transformation type."""
    # The alpha filtration depends on Euclidean distances. An orthonormal basis of the
    # affine hull avoids degeneracy for planar curves in 3D while preserving all distances.
    centered = points - points[0]
    _, singular_values, right_vectors = np.linalg.svd(centered, full_matrices=False)
    if singular_values.size == 0 or singular_values[0] == 0.0:
        raise ValueError("Input points must not all coincide.")
    tolerance = np.finfo(np.float64).eps * max(points.shape) * singular_values[0]
    dimension = int(np.count_nonzero(singular_values > tolerance))
    if dimension == 0:
        raise ValueError("Input points must span a positive-dimensional affine space.")
    if dimension == points.shape[1]:
        return points, dimension, "none"
    basis = right_vectors[:dimension].T
    return centered @ basis, dimension, "orthonormal-affine-hull"


def compute_diagram(points_path: Path, output_dir: Path, degree: int = 1) -> dict:
    """Keep the input and save the diagram, finite pairs, essential births and metadata."""
    points_path = points_path.resolve()
    # Hash the exact bytes about to be analyzed. Rereading after HomCloud runs could
    # record another file if a concurrent process replaced the input.
    input_bytes = points_path.read_bytes()
    points = np.loadtxt(BytesIO(input_bytes), dtype=np.float64, ndmin=2)
    if points.shape[1] not in (2, 3):
        raise ValueError("Input must have two (x y) or three (x y z) columns.")
    ambient_dimension = points.shape[1]
    if not np.isfinite(points).all():
        raise ValueError("Point coordinates must all be finite.")
    if len(np.unique(points, axis=0)) != len(points):
        raise ValueError("Duplicate points are not supported; input has not been changed.")
    analysis_points, intrinsic_dimension, projection = intrinsic_coordinates(points)
    if len(points) < intrinsic_dimension + 1:
        raise ValueError("Not enough points for an intrinsic alpha filtration.")
    if not 0 <= degree < intrinsic_dimension:
        raise ValueError(f"Degree must be between 0 and {intrinsic_dimension - 1} for this input.")

    # Reject even empty existing directories to avoid mixing runs.
    output_dir = output_dir.resolve()
    output_dir.mkdir(parents=True, exist_ok=False)
    pdgm_path = output_dir / "alpha.pdgm"
    # Use radii for this filtration. HomCloud defaults to squared radii.
    with hc.PDList.from_alpha_filtration(
        analysis_points,
        squared=False,
        algorithm="phat-twist",
        save_to=str(pdgm_path),
    ) as diagrams:
        diagram = diagrams.dth_diagram(degree)
        raw_pairs = np.column_stack((diagram.births, diagram.deaths))
        essential_births = np.asarray(diagram.essential_births).copy()

    pairs, diagonal_pairs_discarded = finite_off_diagonal_pairs(raw_pairs)
    if not np.isfinite(essential_births).all() or not (essential_births >= 0).all():
        raise ValueError("Invalid essential births; verify the input geometry and numerical scale.")

    np.savetxt(
        output_dir / "pairs.csv",
        pairs,
        delimiter=",",
        header="birth_radius,death_radius",
        comments="",
        fmt="%.17g",
    )
    np.savetxt(
        output_dir / "essential-births.csv",
        essential_births,
        delimiter=",",
        header="birth_radius",
        comments="",
        fmt="%.17g",
    )
    metadata = {
        "input": str(points_path),
        "input_sha256": hashlib.sha256(input_bytes).hexdigest(),
        "point_count": len(points),
        "ambient_dimension": ambient_dimension,
        "intrinsic_dimension": intrinsic_dimension,
        "affine_projection": projection,
        "homology_degree": degree,
        "filtration": "unweighted alpha",
        "algorithm": "phat-twist",
        "coefficient_field": "F2",
        "parameter": "radius",
        "squared": False,
        "normalization": "none",
        "perturbation": "none",
        "finite_pairs": len(pairs),
        "diagonal_pairs_discarded": diagonal_pairs_discarded,
        "essential_pairs": len(essential_births),
        "homcloud_version": version("homcloud"),
        "numpy_version": version("numpy"),
        "python_version": platform.python_version(),
    }
    (output_dir / "metadata.json").write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return metadata


def main() -> None:
    """Parse CLI arguments and report the number of points in the saved diagram."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "points", type=Path, help="Headerless, whitespace-separated point coordinates"
    )
    parser.add_argument("output_dir", type=Path, help="New directory for this analysis")
    parser.add_argument("--degree", type=int, default=1, help="Homology degree (default: 1)")
    args = parser.parse_args()
    try:
        result = compute_diagram(args.points, args.output_dir, args.degree)
    except (OSError, ValueError) as error:
        parser.exit(1, f"compute_pd: {error}\n")
    print(
        f"H{args.degree}: {result['finite_pairs']} finite pairs, "
        f"{result['essential_pairs']} essential pairs (F2, radius units)."
    )
    print(args.output_dir.resolve())


if __name__ == "__main__":
    main()
