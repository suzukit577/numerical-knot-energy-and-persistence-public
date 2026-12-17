"""Summarize finite diagrams and measure their distances from a reference.

Keep metric conventions here and leave PH generation and CSV handling to the caller.
"""

from dataclasses import dataclass

import numpy as np
from persim import bottleneck, wasserstein


@dataclass(frozen=True)
class PersistenceMetrics:
    """Store a finite diagram's lifetime statistics and distances from the reference."""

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
        """Compute lifetime statistics and two distances for the finite pairs."""
        lifetimes = pairs[:, 1] - pairs[:, 0] if len(pairs) else np.empty(0)
        if np.any(lifetimes < 0.0):
            raise ValueError("persistence pairs must satisfy birth <= death")
        total_l1 = float(np.sum(lifetimes))
        if total_l1 > 0.0:
            # Zero lifetimes carry no probability mass. Omit them to avoid evaluating 0 log 0.
            probabilities = lifetimes[lifetimes > 0.0] / total_l1
            entropy = float(-np.sum(probabilities * np.log(probabilities)))
        else:
            entropy = 0.0
        positive_count = int(np.count_nonzero(lifetimes > 0.0))
        # For one bar log(1) vanishes. Define normalized entropy as zero in this case.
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
        """Convert to the established CSV columns."""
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
    """Use persim's bottleneck convention, including for empty diagrams."""
    if np.array_equal(reference, pairs):
        return 0.0
    if len(reference) == 0 and len(pairs) == 0:
        return 0.0
    if len(reference) == 0 or len(pairs) == 0:
        nonempty = pairs if len(pairs) else reference
        # In the maximum norm the distance to the diagonal is half the lifetime.
        return float(np.max(nonempty[:, 1] - nonempty[:, 0], initial=0.0) / 2.0)
    return float(bottleneck(reference, pairs))


def _wasserstein(reference: np.ndarray, pairs: np.ndarray) -> float:
    """Compute the persim 1-Wasserstein matching cost, including empty diagrams."""
    if np.array_equal(reference, pairs):
        return 0.0
    if len(reference) == 0 and len(pairs) == 0:
        return 0.0
    if len(reference) == 0 or len(pairs) == 0:
        nonempty = pairs if len(pairs) else reference
        # With persim's Euclidean ground metric the diagonal cost is lifetime / sqrt(2).
        return float(np.sum(nonempty[:, 1] - nonempty[:, 0]) / np.sqrt(2.0))
    return float(wasserstein(reference, pairs))
