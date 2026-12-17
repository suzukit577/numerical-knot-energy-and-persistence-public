"""有限 PH 図の要約と基準図からの距離だけを計算する

PH の生成や CSV 入出力は扱わず、指標の数値規約を一か所へ集約する
"""

from dataclasses import dataclass

import numpy as np
from persim import bottleneck, wasserstein


@dataclass(frozen=True)
class PersistenceMetrics:
    """一つの有限 PH 図の寿命要約と、基準図からの距離を保持する"""

    pair_count: int
    maximum: float
    total_l1: float
    total_l2: float
    entropy: float
    normalized_entropy: float
    bottleneck_from_reference: float
    wasserstein_from_reference: float

    @classmethod
    def compute(cls, pairs: np.ndarray, reference: np.ndarray) -> "PersistenceMetrics":
        """有限対の寿命と、基準図からの二つの距離を求める"""
        lifetimes = pairs[:, 1] - pairs[:, 0] if len(pairs) else np.empty(0)
        if np.any(lifetimes < 0.0):
            raise ValueError("persistence pairs must satisfy birth <= death")
        total_l1 = float(np.sum(lifetimes))
        if total_l1 > 0.0:
            # 零寿命対は確率質量を持たない。除外して 0 log 0 の数値的不定形も避ける
            probabilities = lifetimes[lifetimes > 0.0] / total_l1
            entropy = float(-np.sum(probabilities * np.log(probabilities)))
        else:
            entropy = 0.0
        positive_count = int(np.count_nonzero(lifetimes > 0.0))
        # 1 本だけの図では log(1) = 0 になるため、境界規約として正規化値を 0 とする
        normalized_entropy = entropy / np.log(positive_count) if positive_count > 1 else 0.0
        return cls(
            pair_count=len(pairs),
            maximum=float(np.max(lifetimes, initial=0.0)),
            total_l1=total_l1,
            total_l2=float(np.linalg.norm(lifetimes)),
            entropy=entropy,
            normalized_entropy=float(normalized_entropy),
            bottleneck_from_reference=_bottleneck(reference, pairs),
            wasserstein_from_reference=_wasserstein(reference, pairs),
        )

    def as_row(self) -> dict[str, float | int]:
        """既存列との互換性を保ったCSV列へ変換する"""
        return {
            "finite_h1_pairs": self.pair_count,
            "max_persistence": self.maximum,
            "total_persistence": self.total_l1,
            "l2_persistence": self.total_l2,
            "persistence_entropy": self.entropy,
            "normalized_persistence_entropy": self.normalized_entropy,
            "bottleneck_from_initial": self.bottleneck_from_reference,
            "wasserstein_from_initial": self.wasserstein_from_reference,
        }


def _bottleneck(reference: np.ndarray, pairs: np.ndarray) -> float:
    """空図を含めて Bottleneck 距離を persim の規約で扱う"""
    if np.array_equal(reference, pairs):
        return 0.0
    if len(reference) == 0 and len(pairs) == 0:
        return 0.0
    if len(reference) == 0 or len(pairs) == 0:
        nonempty = pairs if len(pairs) else reference
        # L-infinity 距離では (birth, death) から対角線までの距離は寿命の半分になる
        return float(np.max(nonempty[:, 1] - nonempty[:, 0], initial=0.0) / 2.0)
    return float(bottleneck(reference, pairs))


def _wasserstein(reference: np.ndarray, pairs: np.ndarray) -> float:
    """空図を含めて persim の 1-Wasserstein 型対応コストを計算する"""
    if np.array_equal(reference, pairs):
        return 0.0
    if len(reference) == 0 and len(pairs) == 0:
        return 0.0
    if len(reference) == 0 or len(pairs) == 0:
        nonempty = pairs if len(pairs) else reference
        # persim はユークリッド距離を使うため、対角線コストは寿命 / sqrt(2) になる
        return float(np.sum(nonempty[:, 1] - nonempty[:, 0]) / np.sqrt(2.0))
    return float(wasserstein(reference, pairs))
