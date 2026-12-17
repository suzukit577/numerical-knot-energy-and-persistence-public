# Fukuhara-type energy

[日本語](ja/fukuhara-type-energy.md) · [Documentation](README.md)

The `fukuhara` option evaluates the inverse-power sum below. See [optimization](manifold-optimization.md) for the constraints and update rules and the [survey](technical-survey.md) for related work.

## Sources and implementation

Fukuhara [1] introduced the idea of studying polygonal knots through energy. The formulas and experiments used here follow Suzuki [2, `2.2, `3.2].

The C++ implementation was written from the published definitions, independently of the earlier C code. The trefoil and figure-eight lattice vertices were checked against the original thesis inputs. This implementation adds four steps.

- Normalize total length to one.
- Project the gradient onto the tangent space of closed equilateral polygons.
- Restore the constraints numerically.
- Halve trial step sizes and monitor crossings.

The name “Fukuhara-type” identifies the source of the objective. The optimizer combines techniques from several sources.

## Objective

Let the vertices in cyclic order be

```math
v_0,\ldots,v_{N-1}\in\mathbb{R}^3,
\qquad
e_i=v_{i+1\bmod N}-v_i
```

For exponent $a\gt 0$, sum over all distinct pairs of vertices to obtain

```math
E_{N,a}(v)
=\frac{1}{a}\sum_{0\le i\lt j\lt N}\lVert v_i-v_j\rVert^{-a}
```

The sum includes neighboring vertices. The default is `a = 2`. The energy is nonfinite when vertices with different indices coincide.

Under a uniform dilation by $\lambda\gt 0$ we have

```math
E_{N,a}(\lambda v)=\lambda^{-a}E_{N,a}(v)
```

Thus expansion alone would decrease the energy if the scale were free. We fix total length at one and impose

```math
\sum_{i=0}^{N-1}e_i=0,
\qquad
\lVert e_i\rVert=\frac{1}{N}
```

Suzuki [2] used unit edge lengths. Correct for the difference in scale before comparing energies.

## Ambient gradient

Write $r_{ij}=v_i-v_j$. The ambient gradient with respect to vertex $v_i$ is

```math
\nabla_{v_i}E_{N,a}
=-\sum_{j\ne i}\frac{r_{ij}}{\lVert r_{ij}\rVert^{a+2}}
```

`FukuharaEnergy` returns the value and converts the vertex gradient to ambient edge coordinates. Separate routines enforce closure and edge lengths and decide whether to accept a trial. This lets us compare the analytic gradient with finite differences independently of projection and residual tests.

## One update

1. `FukuharaEnergy` computes the ambient edge gradient.
2. `EquilateralPolygonManifold` projects it onto the tangent space.
3. The optimizer forms a direction from the projected gradient or a random tangent proposal.
4. Retract the candidate onto the closed equilateral manifold.
5. Check the constraint residual and clearance along the interpolated path. Apply the selected optimizer's acceptance rule.

With backtracking steepest descent, halve the step until the objective decreases strictly and the geometric checks pass, subject to the trial limit. Only nonlinear conjugate gradients use Armijo decrease. See [update rules](manifold-optimization.md#update-rules) for fixed steps, annealing and references.

## Limitations

The number of summands changes with the vertex count. Fixing the scale alone does not make values at different $N$ directly comparable. This implementation establishes no continuous-energy limit, unique global minimizer or convergence rate for the iteration.

Energy does not identify knot type. For each accepted step the solver separately checks whether the numerical lower bound on distance between nonadjacent edges stays positive throughout linear interpolation.

## References

1. Shinji Fukuhara, “Energy of a Knot,” in *A Fête of Topology*, Academic Press, 1988, pp. 443–451. [National Diet Library catalog](https://ndlsearch.ndl.go.jp/books/R100000002-I000003176632).
2. Takumi Suzuki, “Persistent Homology of Knots” (in Japanese), 20th Mathematics Conference for Young Researchers, 2024. [Technical report](https://www.math.sci.hokudai.ac.jp/~wakate/mcyr/2024/pdf/suzuki_takumi.pdf).
