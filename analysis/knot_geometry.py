"""C++ と異なる候補列挙で折れ線の離隔距離を再計算する

通常は NumPy による境界・内部候補の列挙を使い、条件の悪い辺対だけを
``Fraction`` で再確認することで、C++ の閾値や分岐を共有しない
"""

from dataclasses import dataclass
from fractions import Fraction
from math import sqrt

import numpy as np

FractionVector = tuple[Fraction, Fraction, Fraction]


@dataclass(frozen=True)
class ClearanceWitness:
    """最小離隔と、その値を与える巡回辺ラベルを保持する"""

    distance: float
    first_edge: int
    second_edge: int
    index_separation: int


def _point_segment_squared_distance(
    point: np.ndarray, first: np.ndarray, second: np.ndarray
) -> float:
    direction = second - first
    squared_length = float(direction @ direction)
    if squared_length == 0.0:
        difference = point - first
        return float(difference @ difference)
    parameter = float(np.clip(((point - first) @ direction) / squared_length, 0.0, 1.0))
    difference = point - (first + parameter * direction)
    return float(difference @ difference)


def _floating_segment_squared_distance(
    a: np.ndarray, b: np.ndarray, c: np.ndarray, d: np.ndarray
) -> tuple[float, float]:
    """候補列挙による距離二乗と Gram 行列式の相対値を返す"""
    u = b - a
    v = d - c
    w = a - c
    aa = float(u @ u)
    bb = float(u @ v)
    cc = float(v @ v)
    dd = float(u @ w)
    ee = float(v @ w)
    cross = np.cross(u, v)
    determinant = float(cross @ cross)
    candidates = [
        _point_segment_squared_distance(a, c, d),
        _point_segment_squared_distance(b, c, d),
        _point_segment_squared_distance(c, a, b),
        _point_segment_squared_distance(d, a, b),
    ]
    if determinant > 0.0:
        first_parameter = (bb * ee - cc * dd) / determinant
        second_parameter = (aa * ee - bb * dd) / determinant
        if 0.0 <= first_parameter <= 1.0 and 0.0 <= second_parameter <= 1.0:
            difference = w + first_parameter * u - second_parameter * v
            candidates.append(float(difference @ difference))
    scale = aa * cc
    return max(0.0, min(candidates)), determinant / scale if scale > 0.0 else 1.0


def _fraction(value: float) -> Fraction:
    numerator, denominator = float(value).as_integer_ratio()
    return Fraction(numerator, denominator)


def _fraction_vector(values: np.ndarray) -> FractionVector:
    return (_fraction(values[0]), _fraction(values[1]), _fraction(values[2]))


def _subtract(first: FractionVector, second: FractionVector) -> FractionVector:
    return (
        first[0] - second[0],
        first[1] - second[1],
        first[2] - second[2],
    )


def _add_scaled(first: FractionVector, second: FractionVector, scale: Fraction) -> FractionVector:
    return (
        first[0] + scale * second[0],
        first[1] + scale * second[1],
        first[2] + scale * second[2],
    )


def _dot(first: FractionVector, second: FractionVector) -> Fraction:
    return first[0] * second[0] + first[1] * second[1] + first[2] * second[2]


def _fraction_point_segment_squared_distance(
    point: FractionVector, first: FractionVector, second: FractionVector
) -> Fraction:
    direction = _subtract(second, first)
    squared_length = _dot(direction, direction)
    if squared_length == 0:
        difference = _subtract(point, first)
        return _dot(difference, difference)
    parameter = _dot(_subtract(point, first), direction) / squared_length
    parameter = min(Fraction(1), max(Fraction(0), parameter))
    difference = _subtract(point, _add_scaled(first, direction, parameter))
    return _dot(difference, difference)


def _exact_segment_squared_distance(
    a: np.ndarray, b: np.ndarray, c: np.ndarray, d: np.ndarray
) -> Fraction:
    """入力 double を表す有理数上で制約付き二次問題を厳密に解く"""
    af, bf, cf, df = map(_fraction_vector, (a, b, c, d))
    u = _subtract(bf, af)
    v = _subtract(df, cf)
    w = _subtract(af, cf)
    aa, bb, cc = _dot(u, u), _dot(u, v), _dot(v, v)
    dd, ee = _dot(u, w), _dot(v, w)
    determinant = aa * cc - bb * bb
    candidates = [
        _fraction_point_segment_squared_distance(af, cf, df),
        _fraction_point_segment_squared_distance(bf, cf, df),
        _fraction_point_segment_squared_distance(cf, af, bf),
        _fraction_point_segment_squared_distance(df, af, bf),
    ]
    if determinant != 0:
        first_parameter = (bb * ee - cc * dd) / determinant
        second_parameter = (aa * ee - bb * dd) / determinant
        if 0 <= first_parameter <= 1 and 0 <= second_parameter <= 1:
            difference = _add_scaled(w, u, first_parameter)
            difference = _add_scaled(difference, v, -second_parameter)
            candidates.append(_dot(difference, difference))
    return min(candidates)


def segment_distance(a: np.ndarray, b: np.ndarray, c: np.ndarray, d: np.ndarray) -> float:
    """閉線分 ``ab`` と ``cd`` のユークリッド距離を返す"""
    squared_distance, relative_determinant = _floating_segment_squared_distance(a, b, c, d)
    # 条件の悪い系だけを有理数で再確認し、通常フレームの O(N^2) 検査を重くしない
    if relative_determinant <= 1e-10:
        squared_distance = float(_exact_segment_squared_distance(a, b, c, d))
    return sqrt(max(0.0, squared_distance))


def clearance_witness(points: np.ndarray, minimum_index_separation: int = 2) -> ClearanceWitness:
    """指定した巡回添字距離以上の辺対から最小離隔を返す"""
    count = len(points)
    witness = ClearanceWitness(float("inf"), 0, 0, 0)
    for first in range(count):
        for second in range(first + 1, count):
            forward = second - first
            separation = min(forward, count - forward)
            if separation < minimum_index_separation:
                continue
            distance = segment_distance(
                points[first],
                points[(first + 1) % count],
                points[second],
                points[(second + 1) % count],
            )
            if distance < witness.distance:
                witness = ClearanceWitness(distance, first, second, separation)
    return witness


def minimum_nonadjacent_edge_distance(points: np.ndarray) -> float:
    """頂点を共有する辺対を除外し、折れ線の自己離隔距離を測る"""
    return clearance_witness(points).distance
