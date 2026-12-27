# Architecture

[日本語](ja/architecture.md) · [Documentation](README.md)

Follow a polygon from the C++ solver through Python analysis to the viewer. See the [module guide](module-guide.md) for individual files and the definitions of [Scholtes’ energy](scholtes-mobius-energy.md), [Fukuhara-type energy](fukuhara-type-energy.md), [optimization](manifold-optimization.md) and [PH metrics](persistence-metrics.md) for the mathematics.

## Data flow

![From input geometry to plots](assets/data-flow.svg)

To update the diagram, edit [data-flow.tex](figures/data-flow.tex) and run `make docs-figures`. GitHub displays the generated SVG because it cannot render TikZ directly.

1. C++ constructs a closed polygon. It applies an invertible linear map for comparison or runs energy descent on unit-length equilateral polygons.
2. Python recomputes clearance independently and compares it with the saved C++ values.
3. HomCloud computes degree-one persistence for each frame using vertices or points resampled by arclength in C++.
4. CSV and JSON store coordinates, birth–death pairs, metrics and input sources.
5. The report and dashboard read the saved files.

For multistart experiments C++ generates invertible deformations. Python runs the existing descent procedure for each start, aggregates endpoints, measures diagram distances and generates a static report.

Resolution and optimizer comparisons use the same runner. Python enumerates combinations and collects statistics. C++ samples by arclength and computes shape distance after alignment.

This separation lets readers change the plots without rerunning PH and inspect C++ and Python results independently.

## Directories

| Path | Role | Scope |
| --- | --- | --- |
| `numerics/cli/` | Parse native arguments and handle I/O | Keeps numerical formulas and test code out of the CLI |
| `numerics/knot_energy_flow/` | Polygons, analytic maps, energies, constraints, optimizers and crossing guards | Independent of CLI syntax and PH |
| `numerics/checks/` | Independent checks of gradients, invariants and inputs | Test programs only |
| `analysis/` | Run C++, compute PH with HomCloud, summarize and plot | Delegates optimization to C++ |
| `dashboard/` | Read and display saved runs | Never reruns the solver or PH |
| `scripts/` | Set up, format, test and render documentation figures | No research algorithms |

## C++ and Python

C++ handles repeated geometric calculations, energy, gradients and constrained optimization. Python uses existing PH libraries, assembles tables and renders images and video.

The two communicate through commands, CSV and JSON. Computation is a local batch job. FastAPI only serves saved results to the viewer. Bindings such as pybind11 would be worth considering if Python needed finer-grained access to C++.

## Numerical components

Each part of the C++ library changes for a different reason.

| Component | Example change | Implementation |
| --- | --- | --- |
| Objective | Choose Scholtes or Fukuhara-type energy | `DifferentiableEnergy` |
| Constraints | Change projection or retraction | `EquilateralPolygonManifold` |
| Step rule | Change direction, history, stochastic state or acceptance | `PolygonOptimizer` and three concrete methods |
| Shape comparison | Change arclength matching or rigid alignment | `shape_distance` |
| Crossing monitor | Change clearance tests | `TopologyGuard` |
| Experiment | Change save intervals or budgets | `EnergyFlowExperiment` |

Objectives receive a polygon as an argument. Optimizers reference the objective, manifold and crossing guard and can accept only candidates that pass the geometric checks. Interfaces separate alternative energies and isolate the safety check. `PolygonOptimizer` keeps method selection outside the experiment loop. Steepest descent, nonlinear conjugate gradients and annealing each maintain their own state and direction logic. The common base handles retraction and safety checks. A single `EquilateralPolygonManifold` implements the constraints directly.

## Inputs

The optimizer receives a `ClosedPolygon`, independent of its name. Lattice knots, grids, parametric curves, general torus knots and ordered external vertices all go through normalization, equalization, optimization, monitoring and PH. Lattice and grid inputs already satisfy closure and equal edge lengths, so equalization only checks the conditions.

Preset names do not certify knot type. Lattice subdivision increases point density without changing the polygonal image. External vertices retain the supplied cyclic order.

## Presentation

`generate_repository_report.py` builds comparison plots and both reports for GitHub. `energy_flow_animation.py` synchronizes shape, PH and energy for one run. The local dashboard binds to `127.0.0.1` and lets readers select individual frames. Both views reuse saved data without recomputing energy or PH.

The viewer reads only runs listed in `results.json`. It never scans neighboring directories for local files.

## Verification

- Compare gradients with directional finite differences.
- Test degenerate segments in C++. Recheck distances in Python by candidate enumeration and exact rational arithmetic for ill-conditioned pairs.
- Check tangent orthogonality and linearized closure.
- Test length error, closure residual and the first-order retraction condition at zero.
- Monitor nonadjacent edge distances and bounds along interpolations.
- Compare independent C++ and Python clearance calculations.
- Check the PH radius convention on small known clouds.
- Test metrics with empty, identical and known diagrams.
- Exercise multistart generation, monotone descent, positive clearance, endpoint summaries and report generation on a small example.
- Use pip-audit for dependencies, Bandit for Python and ASan/UBSan for C++.

Combine focused checks with integration tests from native computation through display.
