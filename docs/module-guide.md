# Module guide

[日本語](ja/module-guide.md) · [Documentation](README.md)

Use this index to locate the code behind each step of the [workflow](architecture.md). The mathematical references cover [Scholtes’ energy](scholtes-mobius-energy.md), [Fukuhara-type energy](fukuhara-type-energy.md), [optimization](manifold-optimization.md) and [PH metrics](persistence-metrics.md).

## Source tree

The main source directories are listed below. `examples/` contains reproducible runs. Generated files in `output/` and `.build/` stay outside Git.

```text
.
├── numerics/
│   ├── cli/                           # Native entry points and CSV output
│   │   ├── knot-energy-flow.cpp
│   │   ├── knot-deformation.cpp
│   │   ├── knot-resample-polygon.cpp
│   │   ├── knot-shape-distance.cpp
│   │   └── sample-circle.cpp
│   ├── knot_energy_flow/              # Numerical library independent of PH
│   │   ├── types.hpp
│   │   ├── build_info.hpp
│   │   ├── closed_polygon.{hpp,cpp}
│   │   ├── geometry.{hpp,cpp}
│   │   ├── knot_curve.{hpp,cpp}
│   │   ├── curve_sampling.{hpp,cpp}
│   │   ├── lattice_knot.{hpp,cpp}
│   │   ├── grid_diagram.{hpp,cpp}
│   │   ├── polygon_io.{hpp,cpp}
│   │   ├── linear_deformation.{hpp,cpp}
│   │   ├── differentiable_energy.hpp
│   │   ├── scholtes_mobius_energy.{hpp,cpp}
│   │   ├── fukuhara_energy.{hpp,cpp}
│   │   ├── polygon_manifold.{hpp,cpp}
│   │   ├── topology_guard.{hpp,cpp}
│   │   ├── optimizer.{hpp,cpp}
│   │   ├── projected_gradient_descent.{hpp,cpp}
│   │   ├── conjugate_gradient.{hpp,cpp}
│   │   ├── simulated_annealing.{hpp,cpp}
│   │   ├── shape_distance.{hpp,cpp}
│   │   └── experiment.{hpp,cpp}
│   └── checks/                        # Independent C++ invariant checks
│       ├── geometry-check.cpp
│       ├── knot-energy-check.cpp
│       └── knot-input-check.cpp
├── analysis/                          # PH, time series, tables and reports
│   ├── compute_pd.py
│   ├── frame_persistence.py
│   ├── persistence_metrics.py
│   ├── persistence_series.py
│   ├── result_tables.py
│   ├── knot_geometry.py
│   ├── initial_shape.py
│   ├── energy_flow_config.py
│   ├── energy_flow_run.py
│   ├── native_provenance.py
│   ├── run_knot_energy_flow.py
│   ├── run_knot_deformation.py
│   ├── run_multistart_experiment.py
│   ├── run_numerical_study.py
│   ├── generate_multistart_report.py
│   ├── energy_flow_animation.py
│   └── generate_repository_report.py
├── dashboard/                         # Read-only local display API
│   ├── app.py
│   ├── data_access.py
│   ├── common_figures.py
│   ├── deformation_figures.py
│   ├── history_figures.py
│   └── deformation_views.py
├── frontend/                          # React, TypeScript and Plotly controls
├── examples/                          # Reproducible small experiments
├── docs/                              # Formulas, references, design and usage
├── scripts/                           # Setup, formatters, tests and figures
├── Makefile                           # Development and experiment commands
└── pyproject.toml                     # Python dependencies and tool settings
```

The CLI calls `numerics/knot_energy_flow`. Python runners consume native CSV and call `frame_persistence.py`. The viewer reads saved CSV and JSON. Nothing in `dashboard/` invokes the solver or HomCloud.

## C++ numerics

The objective, constraints, optimization and crossing checks in `numerics/knot_energy_flow/` can be tested separately.

| Module | Responsibility | Handled elsewhere |
| --- | --- | --- |
| `types.hpp` | Shared Eigen vector and array types | Geometry and state |
| `build_info.hpp` | JSON build information for each CLI | Experiment metadata |
| `differentiable_energy.hpp` | Energy and ambient gradient interface | Projection and acceptance |
| `scholtes_mobius_energy.*` | Scholtes’ discrete Möbius energy and edge gradient | Constraints and line search |
| `fukuhara_energy.*` | Fukuhara-type energy and edge gradient | Constraints and line search |
| `knot_curve.*` | Evaluate built-in curves and general torus knots | Sampling and knot certification |
| `curve_sampling.*` | Sample by parameter or approximate arclength | Curve definitions and equalization |
| `lattice_knot.*` | Thesis lattice vertices and unit steps | Optimization and curve sampling |
| `grid_diagram.*` | Validate grids and build a 3D unit lattice cycle | Knot certification and optimization |
| `polygon_io.*` | Read ordered vertices and check syntax and counts | Order inference and equalization |
| `geometry.*` | Segment distances | Polygon state |
| `closed_polygon.*` | Vertex and edge representations, length, length errors and clearance by cyclic index gap | Search directions |
| `shape_distance.*` | Arclength matching and Kabsch alignment | PH and optimization. Reflections are excluded |
| `linear_deformation.*` | Positive-determinant maps and length normalization | CLI, PH and serialization |
| `polygon_manifold.*` | Tangent projection, local retraction and equalization | Objective and crossing decisions |
| `topology_guard.*` | Nonadjacent edge distances and interpolation bounds | Identification of the initial knot |
| `optimizer.*` | Shared settings, diagnostics, trial checks and construction | Method-specific directions and saving runs |
| `projected_gradient_descent.*` | Negative projected gradient, strict-decrease backtracking and fixed steps | Conjugate directions and random trials |
| `conjugate_gradient.*` | PR+ directions, projection transport and Armijo search | Temperature and random state |
| `simulated_annealing.*` | Random tangent proposals, Metropolis tests and cooling | Gradient search directions |
| `experiment.*` | Iteration limits, termination, save times and CSV output | Numerical formulas |

Native entry points in `numerics/cli/`

| File | Role |
| --- | --- |
| `knot-energy-flow.cpp` | Run energy descent |
| `knot-deformation.cpp` | Parse linear deformation arguments and write CSV |
| `knot-resample-polygon.cpp` | Resample equal-arclength PH inputs through standard streams |
| `knot-shape-distance.cpp` | Report shape distance between two vertex lists as CSV |
| `sample-circle.cpp` | Generate the reference cloud for PH radii |

The test binaries in `numerics/checks/` exercise the library independently.

| File | Role |
| --- | --- |
| `knot-energy-check.cpp` | Numerical checks of gradients, constraints and clearance |
| `geometry-check.cpp` | Near-parallel, collinear, contact and crossing cases |
| `knot-input-check.cpp` | Lattice, grid and subdivision invariants |

## Python analysis

| Module | Responsibility | Handled elsewhere |
| --- | --- | --- |
| `compute_pd.py` | Compute degree-one HomCloud PH after isometric reduction to the affine hull when needed | Frame scheduling |
| `persistence_metrics.py` | Summarize a diagram and measure distances to a reference | Computing PH |
| `result_tables.py` | Preserve CSV column order and shapes of empty arrays | Defining metrics |
| `knot_geometry.py` | Recompute nonadjacent edge clearance independently of C++ | Optimization |
| `initial_shape.py` | Input options, subdivision, native arguments and provenance | Run settings and PH |
| `energy_flow_config.py` | Energy names, sources and validation | Shape selection and PH |
| `frame_persistence.py` | Save one cloud and launch HomCloud | Aggregation and configuration |
| `persistence_series.py` | Time series of finite pairs and metrics relative to frame zero | HomCloud internals and run-specific geometry |
| `energy_flow_run.py` | Coordinate C++, clearance checks, PH and summaries for one input | Selection across inputs |
| `native_provenance.py` | Collect Git, platform and native build information | Numerical work and storage |
| `run_knot_energy_flow.py` | Run several starting shapes and write shared metadata | Numerical formulas |
| `run_knot_deformation.py` | Coordinate invertible deformations, PH and summary tables | Energy descent |
| `run_multistart_experiment.py` | Generate ambient-isotopic starts, repeat descent and compare endpoints | Energy, constraints and PH formulas |
| `run_numerical_study.py` | Cross resolutions with methods and compare shapes and PH | Geometry and optimization |
| `generate_multistart_report.py` | Plot and summarize saved multistart runs | Simulation and PH computation |
| `energy_flow_animation.py` | Synchronize shape, PH and energy in GIF and MP4 | Loading data and running computations |
| `generate_repository_report.py` | Read saved data, generate shared figures and render both reports and README summaries | Simulation and PH computation |

## Display and verification

In `dashboard/`, `data_access.py` reads saved results, `common_figures.py` shares plotting conventions, `deformation_figures.py` synchronizes shapes with diagrams, `history_figures.py` plots histories, `deformation_views.py` assembles each view and `app.py` serves FastAPI.

The `scripts/` directory contains setup, checks and documentation tools. `check-analysis.py` tests the C++/Python interface, `check-energy-variants.py` covers additional energies and inputs and `check-dashboard.py` exercises the viewer. `check-module-size.py` reports line counts for review. `check-markdown-math.py` checks GitHub math markup. `render-doc-figures.sh` renders TikZ as SVG.

## Where to make changes

- Change objectives and formulas in the energy modules.
- Change constraints and projections in the manifold module.
- Change directions and acceptance rules in the optimizer.
- Change geometric safety conditions in the crossing guard.
- Update experiments, analysis, display and documentation together when changing saved columns.

When changes repeatedly span these boundaries, extract shared code once a second concrete implementation needs it.

See the [dashboard guide](web-dashboard.md#responsibilities-and-dependencies) for the HTTP and UI layers.
