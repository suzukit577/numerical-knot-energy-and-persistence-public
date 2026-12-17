#!/usr/bin/env python3
"""一つの点群から HomCloud の非加重 Alpha filtration と 1 次 PH を計算する

複数フレームの実行順や指標集計は扱わず、点群ファイルと PH 成果物の境界だけを担う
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
# HomCloud と Matplotlib を読み込む前にキャッシュ先を固定し、ユーザー全体の状態へ
# フォールバックさせず、リポジトリ内だけで解析を再現できるようにする
os.environ.setdefault("MPLCONFIGDIR", str(PROJECT_ROOT / ".cache/matplotlib"))
os.environ.setdefault("XDG_CACHE_HOME", str(PROJECT_ROOT / ".cache"))

import homcloud.interface as hc
import numpy as np


def finite_off_diagonal_pairs(raw_pairs: np.ndarray) -> tuple[np.ndarray, int]:
    """丸め誤差内の対角線対を除き、数値的に意味のある有限対だけを返す"""
    if raw_pairs.size == 0:
        return np.empty((0, 2), dtype=np.float64), 0
    pairs = np.asarray(raw_pairs, dtype=np.float64).reshape((-1, 2))
    if not np.isfinite(pairs).all() or not (pairs >= 0.0).all():
        raise ValueError("Persistence pairs must contain finite nonnegative radii.")
    lifetimes = pairs[:, 1] - pairs[:, 0]
    scale = np.maximum(1.0, np.max(np.abs(pairs), axis=1))
    # 格子点群では同値の単体が多く、理論上の零寿命対が数 ulp だけ負になる
    # 入力を摂動せず、対角線が無限重複度をもつ通常の図の規約に従って除外する
    diagonal_tolerance = 64.0 * np.finfo(np.float64).eps * scale
    if (lifetimes < -diagonal_tolerance).any():
        raise ValueError("A persistence pair has a negative lifetime beyond roundoff.")
    keep = lifetimes > diagonal_tolerance
    return pairs[keep], int(np.count_nonzero(~keep))


def intrinsic_coordinates(points: np.ndarray) -> tuple[np.ndarray, int, str]:
    """距離を保つアフィン包座標と、その次元・変換種別を返す"""
    # Alpha filtration はユークリッド距離だけで決まる。アフィン包の正規直交基底へ
    # 座標を移せば、平面曲線を R^3 で与えても距離を変えずに退化を避けられる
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
    """入力を保持し、図・有限対・本質的生成時刻・メタデータを保存する"""
    points_path = points_path.resolve()
    # 直後に解析するバイト列そのものをハッシュする。後から読み直すと、HomCloudの
    # 計算中に別プロセスが入力を置換した場合に異なるファイルを記録しかねない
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

    # 空であっても既存ディレクトリは上書きせず、異なる計算結果の混在を防ぐ
    output_dir = output_dir.resolve()
    output_dir.mkdir(parents=True, exist_ok=False)
    pdgm_path = output_dir / "alpha.pdgm"
    # HomCloud の既定値は半径の二乗なので、文書の filtration に合わせ半径を使う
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
    """CLI 入力を解釈し、保存した図の点数を報告する"""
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
