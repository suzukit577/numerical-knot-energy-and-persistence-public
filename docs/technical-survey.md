# Knot energies, optimization and point-cloud persistence

[日本語](ja/technical-survey.md) · [Documentation](README.md)

This survey places the experiments in the context of earlier work. For derivations and implementation conventions, see [Scholtes’ discrete Möbius energy](scholtes-mobius-energy.md), [Fukuhara-type energy](fukuhara-type-energy.md), [optimization on closed equilateral polygons](manifold-optimization.md) and [persistence metrics](persistence-metrics.md).

All references here are published papers, reports or software documentation. I conducted the original numerical experiments and wrote the C implementation during my master’s studies. For this project I wrote a new implementation from published formulations so that I could compare inputs, objectives, optimizers and persistence metrics under the same conditions.

## 1. Four aspects of the problem

| Area | Object | Role in the experiment |
| --- | --- | --- |
| Geometry | A closed polygon with ordered vertices | The shape that deforms |
| Energy | A functional of pairwise vertex distances | The objective to optimize |
| Topology | A polygonal curve without self-intersections | A condition to maintain throughout each update |
| Data analysis | The vertex cloud at each time | The input to persistent homology (PH) |

Neither the energy nor point-cloud PH identifies the knot type. The argument for preserving knot type depends on the polygon remaining embedded throughout each update.

## 2. Starting shapes from grid diagrams

A grid diagram has exactly two marks in each row and column. Horizontal and vertical segments connect the marks, with vertical segments passing over horizontal ones at crossings [18]. The implementation places the two sets of segments at different heights to form a closed polygon on the simple cubic lattice. One way to encode a grid is with X and O permutations, as in the Legendrian Knot Atlas [19]. The built-in examples $5_2, 6_1, 6_2, 6_3$ use grid coordinates from the [database-knotinfo distribution](input-data.md#source-of-the-coordinates) of KnotInfo. These coordinates specify the initial shapes. They give no basis for inferring knot type from PH after optimization.

Subdividing each lattice edge by the same factor leaves the polygonal curve unchanged and makes its vertex cloud denser. The subdivision factor is an independent input. The number of vertex pairs affects the discrete energy, and the sample points affect PH. Without a proof of a common continuum limit, results at different subdivisions need separate interpretation.

## 3. Knot energies

Fukuhara proposed an energy for polygonal knots [1]. O’Hara introduced a regularized integral comparing the Euclidean and intrinsic distances between two points on a curve [2]. Freedman, He and Wang studied the Möbius-invariant member of that family [3].

The Fukuhara-type objective here is the inverse-power sum over vertex pairs given in the technical report [4].

```math
E_{N,a}(v)
=\frac{1}{a}\sum_{0\le i\lt j\lt N}\lVert v_i-v_j\rVert^{-a}.
```

The report fixes each edge length at 1. Here the total length is 1. Scaling the polygon by $\lambda$ multiplies the energy by $\lambda^{-a}$, so values at different scales cannot be compared directly. Changing the vertex count also changes the number of pairs.

Both the Scholtes and Fukuhara-type implementations sum over vertex pairs. Neither includes a term that necessarily diverges as two edge interiors approach each other. A separate check guards against self-intersections at each step. When comparing endpoints, examine the closest edge pair, nonlocal clearance, reasons for rejecting steps and final gradient alongside the final energy.

The default objective is the discrete Möbius energy of Scholtes [5, Eq. (2)]. For an equilateral polygon of total length 1, set $h=1/N$ and define

```math
E_{\mathrm{disc}}(v)
=\sum_{i\ne j}h^2
\left(
\lVert v_i-v_j\rVert^{-2}
-d_p(v_i,v_j)^{-2}
\right)
```

Scholtes proved $\Gamma$-convergence of the discrete energy and showed that the regular $N$-gon uniquely minimizes it among equilateral $N$-gons. Neither result guarantees that a finite run of this optimizer reaches a global minimum.

## 4. Optimization on closed equilateral polygons

Write $e_i=v_{i+1}-v_i$ for the edge vectors and $\ell$ for their common length. Up to translation, the configuration space is

```math
\mathcal{P}_{N,\ell}
=\left\{(e_i)\in(S^2_\ell)^N
\mathrel{\Big|}\sum_i e_i=0\right\}
```

Kapovich and Millson [6] studied the moduli spaces of polygons with prescribed edge lengths. This implementation retains three-dimensional coordinates and does not quotient out rotations. The regular, noncollinear part of the configuration space has dimension $2N-3$.

Following the framework of manifold optimization [7, 8], the solver projects the ambient gradient orthogonally onto the tangent space and uses a local retraction to return to a closed equilateral polygon. Newton’s method finds a vector of $3$ multipliers that makes the closure residual $0$ after the edges are normalized to their common length. Near a noncollinear configuration, the implicit function theorem gives $R_e(0)=e$ and $\mathrm{D}R_e(0)=\mathrm{id}$. See [optimization on closed equilateral polygons](manifold-optimization.md) for the derivation.

Steepest descent halves the step size until the objective strictly decreases. It does not impose Armijo’s sufficient decrease condition [9]. The fixed-step comparison permits increases in energy. Nonlinear conjugate gradients use a PR+ direction, vector transport by tangent projection and the Armijo condition. Simulated annealing uses random proposals in the tangent space, Metropolis acceptance [21] and geometric cooling [22]. All methods enforce the same edge lengths and knot-preservation checks. These finite experiments do not establish convergence in general.

## 5. Knot type during an update

Even when the polygons at both ends of a step are embedded, their edges may cross during interpolation. Let $c$ be the minimum distance between nonadjacent edges before the update and $d$ the largest displacement of any vertex. Under linear interpolation of corresponding vertices, the distance between nonadjacent edges stays at least $c-2d$.

The solver checks that this lower bound is positive for every accepted step. It uses double precision throughout. The check provides neither an interval-arithmetic certificate nor a classification of the input knot.

## 6. Persistent homology of the vertex cloud

For a finite point cloud $P\subset\mathbb{R}^3$, the alpha filtration uses finite simplicial complexes to track how the neighborhood of the cloud changes as the radius increases. The algorithmic foundations of persistent homology go back to Edelsbrunner, Letscher and Zomorodian [10]. We use HomCloud [11, 12] to compute finite one-dimensional birth–death pairs over $\mathbb{F}_2$ with radius as the filtration parameter.

By default, PH takes the vertex set

```math
P_t=\{v_0(t),\ldots,v_{N-1}(t)\}
```

and ignores the order in which edges connect the vertices. If you specify a sample count, C++ samples the polygon at equal arc-length intervals, independently of the number of optimization vertices. Even for a fixed knot type, the diagram can change with the embedding or the sampling. Different knot types may also have similar diagrams.

For stability of persistence diagrams, see Cohen-Steiner, Edelsbrunner and Harer [13]. For geometric complexes, see Chazal, de Silva and Oudot [14]. Stability controls changes in the diagram under small input perturbations. It does not make point-cloud PH a knot invariant.

## 7. Summaries and distances between diagrams

Following Chintakunta et al. [15], we compute persistent entropy as the Shannon entropy of the bar lifetimes $\ell_i$ normalized by their sum. Atienza et al. [16] discuss stability and related summary functions.

The bottleneck distance is standard in stability results for persistence diagrams [13]. For a measure-theoretic treatment of Wasserstein distance, see Mileyko, Mukherjee and Harer [17]. The implementation uses the costs defined by `persim`. The [persistence metrics](persistence-metrics.md) page specifies the ground norms and how empty diagrams are handled.

We also report the $L^2$ norm alongside maximum lifetime, total lifetime, persistent entropy and diagram distances. We assume neither monotonicity with respect to energy nor the ability to distinguish knot types.

## 8. Comparing final shapes

To compare endpoints with different vertex counts, we normalize each polygon to unit length and resample it at a common number of equally spaced arc-length positions. We center each point set at its centroid and use the singular value decomposition in Kabsch’s method [20] to find the optimal orientation-preserving rotation. We minimize over cyclic starting positions and both traversal directions, excluding reflections. The resulting RMS discrepancy describes the finite samples. It does not define a distance between knot types.

## 9. Checks and open questions

The current tests check the following properties.

- Agreement between analytic gradients and finite-difference directional derivatives for both objectives.
- Orthogonality and closure after projection onto the tangent space.
- Edge-length errors, closure error and the first-order condition for the retraction.
- Objective decrease in steepest descent, Armijo acceptance in conjugate gradients and reproducibility with a fixed annealing seed.
- A positive interpolation bound for every accepted step across all optimizers.
- Agreement between independent C++ and Python calculations of the distance between nonadjacent edges.
- Support for general torus knots, grid diagrams and external vertex sequences.
- HomCloud’s radius convention and boundary cases for PH metrics.

Open questions include the limit as $N\to\infty$, convergence to a minimizer, formal certification accounting for floating-point error, automatic identification of the input knot type and the statistical relationship between energy and PH metrics.

## References

1. Shinji Fukuhara, “Energy of a Knot,” in *A Fête of Topology*, Academic Press, 1988, pp. 443–451. [Bibliographic record](https://ndlsearch.ndl.go.jp/books/R100000002-I000003176632).
2. Jun O'Hara, “Energy of a Knot,” *Topology* 30 (1991), 241–247. [DOI](https://doi.org/10.1016/0040-9383(91)90010-2).
3. Michael H. Freedman, Zheng-Xu He, and Zhenghan Wang, “Möbius Energy of Knots and Unknots,” *Annals of Mathematics* 139 (1994), 1–50. [Article](https://annals.math.princeton.edu/1994/139-1/p01).
4. Takumi Suzuki, “結び目のパーシステントホモロジー” (Persistent homology of knots), 第 20 回数学総合若手研究集会, 2024. [PDF in Japanese](https://www.math.sci.hokudai.ac.jp/~wakate/mcyr/2024/pdf/suzuki_takumi.pdf).
5. Sebastian Scholtes, “Discrete Möbius Energy,” *Journal of Knot Theory and Its Ramifications* 23 (2014), 1450045. [DOI](https://doi.org/10.1142/S021821651450045X), [arXiv](https://arxiv.org/abs/1311.3056).
6. Michael Kapovich and John J. Millson, “The Symplectic Geometry of Polygons in Euclidean Space,” *Journal of Differential Geometry* 44 (1996), 479–513. [DOI](https://doi.org/10.4310/jdg/1214459218).
7. Nicolas Boumal, *An Introduction to Optimization on Smooth Manifolds*, Cambridge University Press, 2023. [Book website](https://www.nicolasboumal.net/book/).
8. P.-A. Absil, R. Mahony, and R. Sepulchre, *Optimization Algorithms on Matrix Manifolds*, Princeton University Press, 2008. [Book website](https://sites.uclouvain.be/absil/amsbook/).
9. Larry Armijo, “Minimization of Functions Having Lipschitz Continuous First Partial Derivatives,” *Pacific Journal of Mathematics* 16 (1966), 1–3. [DOI](https://doi.org/10.2140/pjm.1966.16.1).
10. Herbert Edelsbrunner, David Letscher, and Afra Zomorodian, “Topological Persistence and Simplification,” *Discrete & Computational Geometry* 28 (2002), 511–533. [DOI](https://doi.org/10.1007/s00454-002-2885-2).
11. [HomCloud documentation](https://homcloud.dev/en/).
12. Ippei Obayashi, Takenobu Nakamura, and Yasuaki Hiraoka, “Persistent Homology Analysis for Materials Research and Persistent Homology Software: HomCloud,” 2021. [arXiv](https://arxiv.org/abs/2112.03610).
13. David Cohen-Steiner, Herbert Edelsbrunner, and John Harer, “Stability of Persistence Diagrams,” *Discrete & Computational Geometry* 37 (2007), 103–120. [DOI](https://doi.org/10.1007/s00454-006-1276-5).
14. Frédéric Chazal, Vin de Silva, and Steve Oudot, “Persistence Stability for Geometric Complexes,” *Geometriae Dedicata* 173 (2014), 193–214. [arXiv](https://arxiv.org/abs/1207.3885).
15. Harish Chintakunta, Thanos Gentimis, Rocío González-Díaz, María-José Jiménez, and Hamid Krim, “An Entropy-Based Persistence Barcode,” *Pattern Recognition* 48 (2015), 391–401. [DOI](https://doi.org/10.1016/j.patcog.2014.06.023).
16. Nieves Atienza, Rocío González-Díaz, and Manuel Soriano-Trigueros, “On the Stability of Persistent Entropy and New Summary Functions for Topological Data Analysis,” *Pattern Recognition* 107 (2020), 107509. [DOI](https://doi.org/10.1016/j.patcog.2020.107509).
17. Yuriy Mileyko, Sayan Mukherjee, and John Harer, “Probability Measures on the Space of Persistence Diagrams,” *Inverse Problems* 27 (2011), 124007. [DOI](https://doi.org/10.1088/0266-5611/27/12/124007).
18. KnotInfo, “Grid Diagrams.” [Data and definitions](https://knotinfo.org/descriptions/grid_notation.html).
19. Wutichai Chongchitmate and Lenhard Ng, “An Atlas of Legendrian Knots,” *Experimental Mathematics* 22 (2013), 26–37. [Data](https://sites.math.duke.edu/~ng/atlas/), [arXiv](https://arxiv.org/abs/1010.3997).
20. Wolfgang Kabsch, “A Discussion of the Solution for the Best Rotation to Relate Two Sets of Vectors,” *Acta Crystallographica Section A* 34 (1978), 827–828. [DOI](https://doi.org/10.1107/S0567739478001680).
21. Nicholas Metropolis, Arianna W. Rosenbluth, Marshall N. Rosenbluth, Augusta H. Teller, and Edward Teller, “Equation of State Calculations by Fast Computing Machines,” *Journal of Chemical Physics* 21 (1953), 1087–1092. [DOI](https://doi.org/10.1063/1.1699114).
22. Scott Kirkpatrick, C. Daniel Gelatt Jr., and Mario P. Vecchi, “Optimization by Simulated Annealing,” *Science* 220 (1983), 671–680. [DOI](https://doi.org/10.1126/science.220.4598.671).
