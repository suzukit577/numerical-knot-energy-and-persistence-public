# Scholtes’ discrete Möbius energy

[日本語](ja/scholtes-mobius-energy.md) · [Documentation](README.md)

The `scholtes` option evaluates the discrete energy below. See [Fukuhara-type energy](fukuhara-type-energy.md) for the comparison objective and [optimization](manifold-optimization.md) for constraints and update rules.

## Definition

Let $p=(v_0, \ldots, v_{N-1})$ be a closed equilateral polygon with $N$ vertices and edge length $h$. Scholtes [1, equation (2)] defines its discrete Möbius energy by

```math
E_{\mathrm{disc}}(p)
=\sum_{i\ne j}
\left(
\frac{1}{\lVert v_i-v_j\rVert^2}
-\frac{1}{d_p(v_i,v_j)^2}
\right)h^2,
```

Here the shorter distance along the polygon is

```math
d_p(v_i,v_j)=h\min\{|i-j|,N-|i-j|\}
```

The implementation visits each unordered pair once and doubles its contribution to recover the ordered double sum.

## Relation to the Fukuhara-type energy

Write the exponent-two Fukuhara-type energy as

```math
E_{N,2}(p)=\frac12\sum_{i\lt j}\frac{1}{\lVert v_i-v_j\rVert^2}
```

For fixed $N$ and $h$ we have

```math
E_{\mathrm{disc}}(p)=4h^2E_{N,2}(p)-C_N,
\qquad
C_N=2\sum_{i\lt j}
\frac{1}{\min\{|i-j|,N-|i-j|\}^2}
```

The gradients on the same equilateral manifold therefore differ by a positive factor. The reported energies and time scales still differ. The solver uses this identity to compute gradients. Python independently evaluates the energy formula.

## Running the model

Scholtes’ energy fixes the exponent at 2.

```sh
make knot-energy-flow \
  ENERGY_FLOW_MODEL=scholtes \
  ENERGY_FLOW_EXPONENT=2
```

In the Python CLI, `--energy scholtes --exponent 2` selects the default explicitly.

## Theory and numerical scope

Scholtes [1] proved $\Gamma$-convergence to the smooth Möbius energy and showed that the regular $N$-gon is the unique global minimizer among equilateral $N$-gons.

A finite projected gradient run here need not converge to a global or local minimum. The code monitors knot type using a clearance bound for nonadjacent edges at each accepted step. The limiting theorem does not certify those steps.

## References

1. Sebastian Scholtes, “Discrete Möbius Energy,” *Journal of Knot Theory and Its Ramifications* 23 (2014), 1450045. [DOI](https://doi.org/10.1142/S021821651450045X), [arXiv](https://arxiv.org/abs/1311.3056).
