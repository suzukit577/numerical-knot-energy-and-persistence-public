# Numerical results

[日本語](ja/numerical-results.md) · [Documentation](README.md)

Compare the bundled runs here or step through the frames in the [local dashboard](web-dashboard.md). For definitions, see [Scholtes’ discrete Möbius energy](scholtes-mobius-energy.md), [Fukuhara-type energy](fukuhara-type-energy.md), [persistence metrics](persistence-metrics.md) and [output columns](data-analysis.md).

![Energy and distance from the initial persistence diagram](assets/energy-ph-comparison.svg)

## A lattice trefoil

[![The trefoil and its persistence diagram over time](assets/energy-ph-evolution.gif)](assets/energy-ph-evolution.mp4)

Select the animation to open the H.264 video. The blue curve shows the current polygon and the dashed gray curve shows the initial 34-vertex lattice trefoil. `ENERGY DROP FROM START` is the relative decrease in energy. `PH SHIFT FROM START` is the bottleneck distance from the initial diagram. `NO-CROSSING MARGIN` bounds the distance between nonadjacent edges from below throughout a step. Edges two indices apart can cap this bound at the edge length $h$, even when distant strands are well separated.

The Fukuhara-type energy (exponent 3) fell from 1350476.244 to 723227.761. The solver attempted 327 of at most 1000 steps and accepted 326. It stopped because the projected gradient norm reached the tolerance. The projected gradient norm fell from 2.38e+07 to 0.0514 with a stopping threshold of 0.1. The bounds were positive at every saved frame and every accepted step passed the crossing check. These checks do not establish local or global minimality.

## Two objectives on three knots

| Energy | Initial shape | Energy change | Final bottleneck distance | Final normalized entropy | Minimum path bound |
| --- | --- | ---: | ---: | ---: | ---: |
| Scholtes discrete Möbius | Trefoil | -6.97% | 0.00464 | 0.618 | 0.02309 |
| Scholtes discrete Möbius | Figure-eight | -39.03% | 0.01216 | 0.540 | 0.00454 |
| Scholtes discrete Möbius | Cinquefoil | -23.16% | 0.01516 | 0.790 | 0.01964 |
| Fukuhara-type | Trefoil | -2.52% | 0.00485 | 0.720 | 0.02154 |
| Fukuhara-type | Figure-eight | -26.37% | 0.00943 | 0.738 | 0.00959 |
| Fukuhara-type | Cinquefoil | -14.18% | 0.01237 | 0.809 | 0.01993 |

All polygons have unit length. The comparison uses 32 vertices, up to 9 frames and 2 trials between frames. The Scholtes exponent is 2 by definition. The Fukuhara-type runs use exponent 3. At exponent 2 and fixed vertex count and edge length, the two objectives differ only by a positive scale factor and an additive constant. Choosing exponent 3 lets a change in objective affect the path. These small tests establish neither a ranking of the objectives nor a general trend by knot type.

## Sensitivity to the starting shape

We applied 3 invertible linear maps to each polygon and ran Scholtes descent for the same trial budget. The panels show normalized energy, bottleneck distance from each run's initial diagram and lower bounds on clearance during updates.

![Energy, persistence and clearance across starting shapes](assets/multistart-comparison.svg)

| Knot | Initial spread | Final energy range | Final spread | Final diagram diameter | Largest final gradient norm | Minimum path bound |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Trefoil | 0.635% | 70.9219–70.922 | 0.000% | 0.000131227 | 2.06568 | 0.00890745 |
| Figure-eight | 0.695% | 116.56–121.796 | 4.492% | 0.00374456 | 1489.66 | 2.32466e-06 |
| Cinquefoil | 1.013% | 122.118–122.12 | 0.002% | 0.000200126 | 9.06043 | 0.0134261 |

Each start used 32 vertices, 9 frames and 2 trials between frames. The 3 starting shapes sample one family of invertible maps over [-0.15, 0.15]. They cover only a narrow range of configurations. The diameter is the maximum pairwise bottleneck distance among the 3 final diagrams for the same knot.

A large terminal gradient can indicate unfinished descent. A small path bound can indicate proximity to a constraint boundary. Finite runs alone cannot distinguish different local minima.

## Further experiments

Run `make numerical-study` to vary the vertex count, optimizer and number of equal-arclength samples for PH. Compare steepest descent, nonlinear conjugate gradients and simulated annealing, with optional fixed steps. Settings and runtime vary, so the study writes a separate `output/analysis/numerical-study-local/study.csv`. See the [column definitions](data-analysis.md#study-output) and [study commands](getting-started.md#resolution-optimizers-and-ph-sampling).
