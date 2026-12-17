# Persistence metrics

[日本語](ja/persistence-metrics.md) · [Documentation](README.md)

This page defines the metrics in `summary.csv`, their units, sources and boundary conventions. See [output data](data-analysis.md) for PH inputs and files and [numerical results](numerical-results.md) for examples.

## Diagrams and notation

For each frame HomCloud computes the unweighted alpha filtration of the vertex cloud with radius as parameter. We retain finite degree-one pairs whose separation from the diagonal exceeds roundoff.

```math
D=\{(b_i,d_i)\}_{i=1}^n,
\qquad
\ell_i=d_i-b_i\ge 0
```

Birth $b_i$, death $d_i$ and lifetime $\ell_i$ have the same units of length as the normalized polygon.

Zero-lifetime pairs belong to the diagonal. Ties in the filtration occur frequently on lattices. To account for rounding, `compute_pd.py` discards pairs satisfying

```math
|d_i-b_i|
\le 64\,\varepsilon_{\mathrm{mach}}
\max(1,|b_i|,|d_i|)
```

This double-precision convention for identifying diagonal pairs leaves input coordinates unchanged.

## Lifetime summaries

Three descriptive columns summarize the lifetime vector directly.

| Column | Definition | Interpretation |
| --- | --- | --- |
| `max_persistence` | $\max_i\ell_i$ | Longest finite lifetime |
| `total_persistence` | $\sum_i\ell_i$ | Sum of finite lifetimes |
| `l2_persistence` | $(\sum_i\ell_i^2)^{1/2}$ | Norm emphasizing longer lifetimes |

All three equal `0` on an empty diagram. They depend on vertex count, sampling locations and length normalization and generally vary within a knot type.

## Persistence entropy

Following Chintakunta et al. [1], divide bar lengths by their sum and compute Shannon entropy of the resulting probability vector. With $L$ the sum of positive lifetimes, this gives

```math
L=\sum_i\ell_i,
\qquad
p_i=\frac{\ell_i}{L},
\qquad
H(D)=-\sum_i p_i\log p_i.
```

We use natural logarithms. Changing the base scales $H$ by a constant. For $n_+$ positive lifetimes define

```math
H_{\mathrm{norm}}(D)=\frac{H(D)}{\log n_+}
```

For $n_+\ge 2$ the result satisfies $0\le H_{\mathrm{norm}}\le 1$ independently of the logarithm base. Atienza et al. [2] discuss stability and summary functions.

Chintakunta et al. assign finite lengths to infinite bars. Here `compute_pd.py` saves essential classes separately and entropy uses only finite pairs. Use the same convention for essential and finite pairs before comparing results.

Set `normalized_persistence_entropy = 0` on empty diagrams, diagrams with zero total lifetime and diagrams with only one positive lifetime, where normalization would be undefined. Omit zero lifetimes from the sum to avoid evaluating $0\log 0$.

Higher normalized entropy indicates more uniform lifetime shares. On its own it tells us little about the number of holes, knot complexity or energy.

## Bottleneck distance

Augment diagrams $D,E$ with the diagonal at infinite multiplicity. Their bottleneck distance is

```math
d_B(D,E)
=\inf_{\gamma:D\to E}
\sup_{x\in D}\lVert x-\gamma(x)\rVert_\infty
```

Here $\gamma$ ranges over bijections allowing matches to the diagonal. See Cohen-Steiner, Edelsbrunner and Harer [3] for the metric and its stability.

`bottleneck_from_initial` measures distance from frame zero using `persim.bottleneck` [5]. Matching $(b, d)$ to the diagonal costs $(d-b)/2$. If one diagram is empty, the distance is half the longest lifetime of the other.

## Wasserstein matching cost

Mileyko, Mukherjee and Harer [4] develop the general Wasserstein framework for diagrams. Following `persim.wasserstein` [5], `wasserstein_from_initial` records the total 1-Wasserstein matching cost with Euclidean ground distance.

```math
W_{1,2}(D,E)
=\inf_{\gamma:D\to E}
\sum_{x\in D}\lVert x-\gamma(x)\rVert_2.
```

`persim` finds an optimal assignment by the Hungarian algorithm. Matching $(b,d)$ to the diagonal costs $(d-b)/\sqrt{2}$. Against an empty diagram this gives total lifetime divided by $\sqrt{2}$.

Other conventions use the $L^\infty$ ground norm or raise costs to power $p$ and take the $1/p$ power of their sum. Check the norm and aggregation rule before comparing columns called “Wasserstein distance.”

## Implementation and tests

- `analysis/persistence_metrics.py` computes lifetime summaries, entropy and distances.
- `analysis/compute_pd.py` extracts finite degree-one pairs with HomCloud.
- `scripts/check-analysis.py` tests empty, small known and identical diagrams.

These statistics do not establish significance. For controlled comparisons, fix the vertex count, total length, filtration, coefficient field and treatment of finite pairs.

## References

1. Harish Chintakunta, Thanos Gentimis, Rocío González-Díaz, María-José Jiménez, and Hamid Krim, “An Entropy-Based Persistence Barcode,” *Pattern Recognition* 48 (2015), 391–401. [DOI](https://doi.org/10.1016/j.patcog.2014.06.023), [Manuscript](https://idus.us.es/items/00ded3ee-a5b6-49cf-9240-678ab8e355f3).
2. Nieves Atienza, Rocío González-Díaz, and Manuel Soriano-Trigueros, “On the Stability of Persistent Entropy and New Summary Functions for Topological Data Analysis,” *Pattern Recognition* 107 (2020), 107509. [DOI](https://doi.org/10.1016/j.patcog.2020.107509).
3. David Cohen-Steiner, Herbert Edelsbrunner, and John Harer, “Stability of Persistence Diagrams,” *Discrete & Computational Geometry* 37 (2007), 103–120. [DOI](https://doi.org/10.1007/s00454-006-1276-5).
4. Yuriy Mileyko, Sayan Mukherjee, and John Harer, “Probability Measures on the Space of Persistence Diagrams,” *Inverse Problems* 27 (2011), 124007. [DOI](https://doi.org/10.1088/0266-5611/27/12/124007).
5. scikit-tda, `persim` documentation: [`bottleneck`](https://persim.scikit-tda.org/en/latest/reference/stubs/persim.bottleneck.html) and [`wasserstein`](https://persim.scikit-tda.org/en/latest/reference/stubs/persim.wasserstein.html).
