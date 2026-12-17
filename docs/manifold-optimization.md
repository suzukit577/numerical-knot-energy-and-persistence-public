# Optimization on closed equilateral polygons

[日本語](ja/manifold-optimization.md) · [Documentation](README.md)

We minimize polygonal knot energy subject to closure and equal edge lengths. The feasible set, tangent space, step rules and crossing checks play distinct roles. See the [module guide](module-guide.md) for the corresponding files.

## Configuration space

Let $v_0, \ldots, v_{N-1}\in\mathbb{R}^3$ be the vertices. Define the cyclic edge vectors by

```math
e_i=v_{i+1\bmod N}-v_i
```

For fixed edge length $\ell\gt 0$, the configuration space of closed polygons is

```math
\mathcal{P}_{N,\ell}
=
\left\{
(e_0,\ldots,e_{N-1})\in(S^2_{\ell})^N
\mathrel{\Big|}
\sum_{i=0}^{N-1}e_i=0
\right\}
```

Edge coordinates remove translations while retaining vertex labels and spatial orientation.

The product manifold $(S^2_{\ell})^N$ has dimension $2N$. The closure map $F(e)=\sum_i e_i$ has derivative

```math
\mathrm{D}F_e(z)=\sum_{i=0}^{N-1}z_i,
\qquad
\langle z_i,e_i\rangle=0.
```

Unless all edges are collinear, $\mathrm{D}F_e$ is surjective. Thus near a noncollinear configuration, $\mathcal{P}_{N,\ell}$ is a smooth manifold of dimension $2N-3$. See Kapovich and Millson [1] on moduli spaces of polygons with fixed edge lengths.

## Orthogonal projection

At $e\in\mathcal{P}_{N,\ell}$ the tangent space is

```math
T_e\mathcal{P}_{N,\ell}
=
\left\{
z=(z_i)_{i=0}^{N-1}
\mathrel{\Big|}
\langle z_i,e_i\rangle=0,
\quad
\sum_{i=0}^{N-1}z_i=0
\right\}.
```

Use the ambient product metric. For unit edge directions $u_i=e_i/\ell$, let $P_i=I-u_i u_i^{\mathsf T}$. Project the ambient edge gradient $g_i$ by solving

```math
z_i=P_i(g_i-\lambda),
\qquad
\left(\sum_i P_i\right)\lambda=\sum_iP_i g_i
```

`EquilateralPolygonManifold` solves the three-dimensional system on the right with Eigen's `FullPivLU`. It reports failure if rank loss at or near a collinear configuration prevents a reliable projection.

This is the standard construction of the Riemannian gradient by orthogonal projection [2, 3]. The objective supplies the energy and ambient gradient. The manifold supplies the projection.

## Restoring the constraints

For $\eta\in T_e\mathcal{P}_{N,\ell}$ set $a_i=e_i+\eta_i$. Solve for $\lambda\in\mathbb{R}^3$ from

```math
\Phi(\eta,\lambda)
=\sum_i \ell\frac{a_i-\lambda}{\lVert a_i-\lambda\rVert}=0
```

and use the local map

```math
R_e(\eta)_i
=\ell\frac{e_i+\eta_i-\lambda(\eta)}
{\lVert e_i+\eta_i-\lambda(\eta)\rVert}
```

Each edge has length $\ell$ by construction. Closure follows from $\Phi=0$. For noncollinear configurations the matrix

```math
\mathrm{D}_{\lambda}\Phi(0,0)
=-\sum_i (I-u_i u_i^{\mathsf T})
```

is invertible. The implicit function theorem gives $\lambda(\eta)$ near zero. If $z\in T_e\mathcal{P}_{N,\ell}$ then $\sum_i z_i=0$ and $(I-u_i u_i^{\mathsf T})z_i=z_i$. Differentiating $\Phi(tz,\lambda(tz))=0$ at $t=0$ gives $\mathrm{D}\lambda(0)[z]=0$, hence

```math
R_e(0)=e,
\qquad
\mathrm{D}R_e(0)[z]=z
```

This establishes the first-order retraction conditions locally at noncollinear configurations [2, 3]. A damped Newton method solves the $3$-dimensional multiplier equation, rejecting singular systems and trials that fail to reduce the residual. The numerical checks measure both constraint residuals and the limit $\{R_e(hz)-e\}/h\to z$.

Initialization alone alternates between normalization onto the edge spheres and projection onto the closure subspace. This preprocessing lacks the first-order retraction property. Each transition undergoes a crossing check before optimization begins.

## Update rules

### Steepest descent

One backtracking step in `ProjectedGradientDescent` works as follows.

1. Project the ambient gradient and take its negative.
2. Choose an initial step so the largest edge displacement is about 5% of the target edge length.
3. Retract the trial onto the constraint manifold.
4. Test the residual, the crossing condition and strict decrease of the objective.
5. On failure, halve the step and retry, allowing at most 50 trials.

For projected gradient $g_k$, the stopping test is

```math
\lVert g_k\rVert
\le \max\{\mathtt{atol},\mathtt{rtol}\lVert g_0\rVert\}
```

`--gradient-tolerance` sets $\mathtt{atol}$ and `--relative-gradient-tolerance` sets $\mathtt{rtol}$. Their defaults of $10^{-8}$ and $0$ reproduce the original absolute threshold. Reaching the iteration cap gives `maximum_iterations`. Failure to find a safe acceptable step gives `step_rejected`. Neither is a gradient stop. The test implies no local minimality or convergence rate.

Shrinking trial steps follows standard backtracking line search [2, 3]. For this method the energy test requires only

```math
E(v_{k+1})\lt E(v_k)
```

This strict decrease need not be proportional to the step and directional derivative as in Armijo [4]. We make no convergence claim.

The `fixed-step` baseline tries the requested step once without halving. It allows energy increases while retaining the retraction and crossing tests of `gradient-descent`. This revisits the thesis approach with different constraint and safety checks from the original C code.

### Nonlinear conjugate gradients

`RiemannianConjugateGradient` uses Polak–Ribière+ (PR+). Orthogonal projection to the current tangent space transports the previous gradient $g_{k-1}$ and direction $d_{k-1}$. With this transport $\mathcal{T}$, the coefficient and direction are

```math
\beta_k
=\max\left\{0,
\frac{\langle g_k,g_k-\mathcal{T}g_{k-1}\rangle}
{\langle g_{k-1},g_{k-1}\rangle}
\right\},
\qquad
d_k=-g_k+\beta_k\mathcal{T}d_{k-1}
```

If $\langle g_k, d_k\rangle$ is nonnegative, discard history and restart with $d_k=-g_k$. Halve the step $\alpha$ until the Armijo inequality [4]

```math
E(R_{e_k}(\alpha d_k))
\le E(e_k)+c_1\alpha\langle g_k,d_k\rangle,
\qquad c_1=10^{-4}
```

and both the residual and crossing checks hold, subject to the trial limit. This finite-precision implementation carries no guarantee of global convergence or convergence rate.

### Simulated annealing

`SimulatedAnnealing` projects independent standard Gaussian vectors for the edges onto the tangent space. It uses the upper 53 bits of `mt19937_64` to construct uniforms directly and applies Box–Muller to avoid dependence on the standard library's distribution algorithms. Scale the largest edge displacement to a specified fraction of the common length. After the usual retraction and geometric checks, accept a trial with energy change $\Delta E$ at temperature $T$ with probability

```math
\min\{1,\exp(-\Delta E/T)\}
```

This is the Metropolis rule [5, 6]. Cool by $T_{k+1}=qT_k$ after every proposal, including rejections. A positive `--initial-temperature-scale` multiplies the median $|\Delta E|$ from 16 pilot proposals to set $T_0$. The default $0$ uses the absolute temperature supplied by `--initial-temperature`.

The budget is `(frames - 1) * steps_per_frame`. The `iteration` column counts attempts including stopping checks, and `accepted_step` counts accepted moves.

## Monitoring knot type

The space $\mathcal{P}_{N,\ell}$ includes self-intersecting polygons. Let $\Sigma$ denote configurations with intersecting nonadjacent edges. Embedded polygons lie in

```math
\mathcal{P}^{\mathrm{emb}}_{N,\ell}
=\mathcal{P}_{N,\ell}\setminus\Sigma
```

The endpoints of a continuous path in this space are ambient isotopic.

Let $c$ be the minimum distance between nonadjacent edges before a step and $d$ the largest vertex displacement. Straight interpolation of corresponding vertices moves each edge by at most $d$, so clearance stays at least $c-2d$. Acceptance requires a positive lower bound along the path and positive clearance at the candidate.

The test does not identify the initial knot. Segment distances use four endpoint-to-segment candidates and an interior stationary point when feasible. For nearly parallel edges, the guard replaces one segment by a parallel proxy, then subtracts the Hausdorff error and a rounding margin from the proxy distance. Separating the diagnostic distance from the conservative bound reduces the risk of overestimation near degeneracy. This is a double-precision numerical check with explicit margins, without interval certification.

## Why check crossings separately?

Each optimizer applies its energy rule independently of the crossing check. Both energies sum over vertex pairs, so neither directly repels edge interiors. `TopologyGuard` therefore bounds clearance along a separate straight interpolation of old and new vertices. No guarantee about the path traced by the retraction solver is required.

## Implementation and tests

| Role | C++ implementation | Main checks |
| --- | --- | --- |
| Objective and ambient gradient | `ScholtesMobiusEnergy`, `FukuharaEnergy` | Directional finite differences |
| Tangent space and retraction | `EquilateralPolygonManifold` | Orthogonality, closure, length errors and first-order condition |
| Steepest descent | `ProjectedGradientDescent` | Decrease and gradient stopping |
| Conjugate gradients | `RiemannianConjugateGradient` | Armijo, restart and constraint residuals |
| Annealing | `SimulatedAnnealing` | Seed reproducibility, temperature and residuals |
| Embedding | `SegmentClearanceGuard` | Clearance and interpolation bounds |

## References

1. Michael Kapovich and John J. Millson, “The Symplectic Geometry of Polygons in Euclidean Space,” *Journal of Differential Geometry* 44 (1996), 479–513. [DOI](https://doi.org/10.4310/jdg/1214459218).
2. P.-A. Absil, R. Mahony, and R. Sepulchre, *Optimization Algorithms on Matrix Manifolds*, Princeton University Press, 2008. [Authors’ site](https://sites.uclouvain.be/absil/amsbook/).
3. Nicolas Boumal, *An Introduction to Optimization on Smooth Manifolds*, Cambridge University Press, 2023. [Author’s site](https://www.nicolasboumal.net/book/).
4. Larry Armijo, “Minimization of Functions Having Lipschitz Continuous First Partial Derivatives,” *Pacific Journal of Mathematics* 16 (1966), 1–3. [DOI](https://doi.org/10.2140/pjm.1966.16.1).
5. Nicholas Metropolis, Arianna W. Rosenbluth, Marshall N. Rosenbluth, Augusta H. Teller, and Edward Teller, “Equation of State Calculations by Fast Computing Machines,” *Journal of Chemical Physics* 21 (1953), 1087–1092. [DOI](https://doi.org/10.1063/1.1699114).
6. Scott Kirkpatrick, C. Daniel Gelatt Jr., and Mario P. Vecchi, “Optimization by Simulated Annealing,” *Science* 220 (1983), 671–680. [DOI](https://doi.org/10.1126/science.220.4598.671).
