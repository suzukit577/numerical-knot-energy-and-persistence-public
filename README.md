# Numerical Knot Energy and Persistence

[![CI](https://github.com/suzukit577/numerical-knot-energy-and-persistence-public/actions/workflows/ci.yml/badge.svg)](https://github.com/suzukit577/numerical-knot-energy-and-persistence-public/actions/workflows/ci.yml)

[日本語](docs/ja/README.md) · [Documentation](docs/README.md) · [Numerical results](docs/numerical-results.md) · [Run locally](#run-locally)

**When knot energy decreases, how much does the persistence diagram change?** We track a polygonal knot as it deforms. At each saved step, we measure its energy and compute one-dimensional persistent homology (PH). The persistence diagram records the radii at which loops appear and disappear as balls centered on the vertices grow.

[![A trefoil deforms alongside its persistence diagram and energy history](docs/assets/energy-ph-evolution.gif)](docs/assets/energy-ph-evolution.mp4)

The animation starts with a 34-vertex lattice trefoil. The solid blue curve shows the current shape. The dashed gray curve marks the starting shape. In the upper-right diagram, each point represents a loop. The farther a point lies from the diagonal, the wider the range of radii over which the loop persists. The lower-right plot shows the energy relative to its initial value.

This run uses a [Fukuhara-type energy](docs/fukuhara-type-energy.md) with exponent $a=3$. It stops when the projected gradient norm reaches $0.1$ or less. That stopping rule alone cannot establish that the final shape minimizes the energy.

## What changed in three examples?

A separate comparison used [Scholtes’ discrete Möbius energy](docs/scholtes-mobius-energy.md), 32 vertices, unit total length and 16 accepted steps for each knot. The [bottleneck distance](docs/persistence-metrics.md) measures the change between the initial and final persistence diagrams.

<!-- generated:comparison:start -->
| Knot | Energy decrease | Bottleneck distance |
| --- | ---: | ---: |
| Trefoil | 6.97% | 0.00464 |
| Figure-eight | 39.03% | 0.01216 |
| Cinquefoil | 23.16% | 0.01516 |
<!-- generated:comparison:end -->

The figure-eight lost the largest percentage of its energy. The cinquefoil had the largest bottleneck distance. Three runs are too few to establish a general relationship between these measurements.

## How the experiment works

1. Start with a closed polygon. For steepest descent, the C++20 solver projects the energy gradient onto the tangent space of the constraint manifold. After a trial step, it restores the edge lengths and closes the polygon.
2. Before accepting a step, the solver checks that nonadjacent edges stay apart as the vertices move along straight lines to their trial positions. Both the numerical lower bound along that path and the separation at the trial position must be positive.
3. Python computes PH from the vertex positions in each saved frame. You can compare the diagrams across time, starting shapes, and discretizations.

The solver uses double precision. The separation check gives numerical evidence that the edges stayed apart, but it cannot prove that the knot type was preserved. Point-cloud PH alone cannot identify the knot type either.

## How much does the starting shape matter?

We applied three invertible linear maps with positive determinant to the same polygon. Each starting shape has the same knot type. We ran the same descent procedure from each shape, then compared energies, persistence diagrams and the smallest clearance bounds.

<!-- generated:multistart:start -->
Across 3 starting shapes for the figure-eight knot, the relative spread in final energy was 4.492%. Run `figure-eight-start-00` had the smallest clearance between edges at least three indices apart (1.82e-05). In its last frame, the closest nonadjacent edges were 7 and 24, with a cyclic gap of 15. These endpoints do not establish distinct local minima. Vertex repulsion does not act directly on edge interiors, so check the gradient, the closest pair and the reasons for rejected steps as well.
<!-- generated:multistart:end -->

Why does the spread grow to 26.261% with a larger budget? The [figure-eight follow-up](docs/figure-eight-stopping.md) traces the last accepted steps at 32, 48 and 64 vertices. All nine runs stopped before meeting the gradient tolerance.

![Normalized energy, diagram distance and clearance for three starts](docs/assets/multistart-comparison.svg)

## Run locally

To explore the bundled examples, install Python 3.11 or later, [uv](https://docs.astral.sh/uv/), Make, Node.js 22.12 or later and npm. From the repository root, run `make dashboard` and open [the local dashboard](http://127.0.0.1:8501). Use the slider to compare frames. No API key or new simulation is required.

To run the numerical experiments, use a Git clone and a C++20 compiler. Run `make python-setup numerics`, then `make check-analysis` and `make knot-energy-flow`. Results go to `output/analysis/`. The [setup guide](docs/getting-started.md), [optimization details](docs/manifold-optimization.md) and [output formats](docs/data-analysis.md) explain the input conventions and how to reproduce the runs.

The dashboard opens in English. Choose **日本語** or **English** to switch languages without losing the selected view, filters or frame. The browser remembers this choice when local storage is available.

![A saved deformation and its persistence diagram in the local dashboard](docs/assets/dashboard-overview.png)

The [dashboard](docs/web-dashboard.md) listens on the loopback interface only. The solver records the Git commit and whether the working tree has changes. Dependencies and caches stay in `.venv/`, `.native-env/` and `.cache/`.

| Experiment | Command | What to compare |
| --- | --- | --- |
| Invertible deformation | `make knot-deformation` | Geometry and PH under a map that preserves knot type |
| Constrained descent | `make knot-energy-flow` | Energy, gradients and clearance at each saved frame |
| Multiple starts | `make multistart` | Endpoint variation under a fixed iteration budget |
| Resolution and method | `make numerical-study` | Procrustes RMS distances between final shapes at different vertex counts |

You can vary the polygon resolution while holding the number of equal-arclength samples for PH fixed. The study compares steepest descent, nonlinear conjugate gradients and simulated annealing. A fixed-step variant is available for historical comparisons. The [research plan](docs/research-plan.md) describes the comparisons still to run.

## What the checks establish

In the bundled steepest descent runs, every accepted update reduced the objective, met the edge length tolerance and passed the positive clearance test. The initial labels have not been certified by an independent knot classifier. These finite runs establish neither convergence to a local or global minimum nor convergence to a continuous energy as the vertex count grows. They also give no general monotonic relationship between energy and PH.

## Background

This independent project revisits numerical experiments from the author's master's research. The author wrote the original C implementation and ran the experiments in the [technical report](https://www.math.sci.hokudai.ac.jp/~wakate/mcyr/2024/pdf/suzuki_takumi.pdf). The C++20 rewrite retains the original lattice vertices for the trefoil and figure-eight. Theoretical results from the thesis and ongoing research notes are outside the scope of this repository. The project has no affiliation with the author's current or former institutions.

See the [literature survey](docs/technical-survey.md) for the published definitions and the [architecture](docs/architecture.md) for how the solver, analysis and viewer fit together.

## Data and license

The [bundled runs](examples/README.md) use this implementation. The trefoil and figure-eight lattice coordinates come from the author’s research. Four more lattice inputs are derived from grid diagrams in [database-knotinfo 2026.12.7](https://pypi.org/project/database-knotinfo/2026.12.7/), whose distribution includes GPLv3. See [input sources and conversion](docs/input-data.md) for details.

The author’s code and other original material are available under the [GNU GPL v3.0 or later](LICENSE) unless otherwise specified. External data and dependencies retain their own terms. [Citation information](CITATION.cff).
