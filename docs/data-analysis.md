# Output data

[日本語](ja/data-analysis.md) · [Documentation](README.md)

This guide explains what the solver and the persistent homology (PH) analysis save. See [setup](getting-started.md), [inputs](input-data.md), [Scholtes’ energy](scholtes-mobius-energy.md) and [Fukuhara-type energy](fukuhara-type-energy.md).

## Input to PH

The bundled invertible deformations use standard trefoil and figure-eight parametrizations. Energy descent accepts lattice knots, grid diagrams, preset curves, general torus knots and external vertices. C++ normalizes total length to one and restores equal lengths and closure before descent.

PH uses a point cloud at each frame. The default cloud contains the polygon vertices. With `--ph-points M`, C++ samples $M$ equal-arclength points independently of the optimization resolution. HomCloud computes the unweighted alpha filtration over $\mathbb{F}_2$ with a radius parameter and saves finite degree-one birth–death pairs. Connectivity enters resampling only.

When a cloud spans a proper affine subspace, as for a planar circle in $\mathbb{R}^3$, PH uses orthonormal coordinates in that affine hull. The isometry preserves pairwise distances, the alpha filtration and the diagram. `frame-*.txt` retains the original coordinates. `metadata.json` records `ambient_dimension`, `intrinsic_dimension` and `affine_projection`. No perturbation or replacement of the polygon coordinates is necessary.

Lattice ties can move zero-lifetime pairs a few ulps off the diagonal. The implementation excludes pairs within 64 machine epsilons at the scale specified in [persistence metrics](persistence-metrics.md) and records the count in each frame's `metadata.json`. Larger negative lifetimes are errors. The input remains unchanged.

## Output layout

Each `<label>` is a built-in name such as `trefoil` or a label supplied with `--input LABEL=PATH`.

```text
results.json
<label>/
  input-points.txt       # External inputs only
  trajectory.csv
  summary.csv
  pairs.csv
  frames/
    frame-000.txt
    frame-000-h1/
      alpha.pdgm
      pairs.csv
      diagram.png
      metadata.json
```

- `results.json` lists shared settings, PH conventions, sources and per-input summaries.
- `input-points.txt` preserves the external input read by C++.
- `trajectory.csv` records vertex coordinates and C++ diagnostics for each frame.
- `summary.csv` contains framewise geometry, energy and PH metrics.
- `pairs.csv` contains finite degree-one birth–death pairs with frame numbers.
- `frames/` stores PH inputs, HomCloud plots, binary diagrams and metadata.

`results.json` records the optimizer and its settings at the top level. Seed and temperature fields are `null` outside annealing. A positive `initial_temperature_scale` multiplies the median $|\Delta E|$ from 16 pilot proposals. Each input records the resulting `resolved_initial_temperature`. `frame_count_limit` is the requested cap. `frame_count` is the actual shared count, or `null` if counts differ. In that case read `saved_frame_count` for each entry in `knots`. These entries also record trials, acceptances, rejection reasons, evaluation counts and elapsed time.

`provenance` records the commit, working tree status, OS, Python, C++ compiler, standard library, Eigen and build flags. A fixed seed yields random bits independently of standard library distributions. Results need not agree byte for byte across platforms because functions such as `sin`, `cos` and `log` can differ in their least significant bits.

Per-frame `metadata.json` records the input SHA-256, ambient and intrinsic dimensions, excluded diagonal pairs and versions of Python, NumPy and HomCloud. The bundled frame series in `examples/` retain `results.json` and the three CSV files used for display. Rerun to generate individual point clouds, diagrams and metadata.

## Multistart output

`make multistart` groups several descents into one experiment. Its additional outputs accompany the usual frame data.

```text
results.json
starts.csv
starts/<knot>/deformation.csv
starts/<knot>/start-XX.txt
energy-flow/<label>/...
runs.csv
knot-summary.csv
multistart-comparison.svg
report.md
```

- `starts.csv` lists starting labels, knot names, deformation parameters and point files.
- `runs.csv` gives initial and final energies, decreases, clearances and terminal PH summaries.
- `knot-summary.csv` gives initial and final energy spreads and maximum final diagram distances by knot.
- `report.md` summarizes settings, plots, results by knot and limits on interpretation.

`terminal_bottleneck_diameter` and `terminal_wasserstein_diameter` are the largest distances between final diagrams over all pairs of starts for one knot. Inspect `maximum_final_gradient_norm` and `minimum_transition_bound` before interpreting endpoints. The diameter describes a finite sample and tells us neither the size of a limit set nor the diameter of the minimizers.

## Interpreting frames

Frame zero follows unit-length normalization and monitored equalization. `input-points.txt` precedes preprocessing. `frames/frame-000.txt` contains the resulting points for PH.

Several trials may fall between frames. Annealing rejections increment `iteration` without increasing `accepted_step`. `transition_clearance_lower_bound` is the smallest bound across accepted updates in that interval. With no accepted step, it records the clearance bound at the current polygon. It does not interpolate directly between the two saved frames.

On a gradient stop, search failure or temperature floor, save the terminal state once. Runs can have different frame counts because the solver does not pad them with duplicate frames.

`time` maps the saved frames of one run linearly from $0$ to $1$ for display. It measures neither physical time nor work. Early termination means that equal `time` can represent different iteration counts. Overlaid runs and the energy dashboard use `accepted_step` instead. The invertible-map view retains `time` as its deformation parameter.

## Measurements

| Column | Meaning |
| --- | --- |
| `energy` | Objective selected by `energy_model` in `results.json` |
| `gradient_norm` | Norm of the gradient projected onto the closed equilateral tangent space |
| `iteration` | Attempts including stopping checks |
| `accepted_step` | Accepted updates |
| `termination_code` | 0 ongoing, 1 gradient tolerance, 2 iteration limit, 3 search failure, 4 invalid gradient, 5 temperature floor, 6 invalid direction |
| `converged` | 1 only when `termination_code` is 1 |
| `temperature` | Temperature used for the latest annealing proposal, otherwise 0 |
| `polygon_length` | Total polygon length, fixed at one during energy descent |
| `max_edge_error` | Largest absolute deviation from `1/N` |
| `min_nonadjacent_edge_distance` | Smallest distance between edges with no shared vertex |
| `min_clearance_edge_i`, `min_clearance_edge_j` | Cyclic indices of a closest pair |
| `min_clearance_index_separation` | Cyclic gap between those indices |
| `nonlocal_clearance` | Diagnostic minimum restricted to cyclic gaps of at least three |
| `transition_clearance_lower_bound` | Numerical lower bound on clearance along accepted straight interpolations |
| `rejected_by_retraction`, `rejected_by_guard`, `rejected_by_energy` | Cumulative rejections by constraint restoration, crossing checks and energy tests |
| `energy_evaluations`, `gradient_evaluations` | Cumulative optimizer evaluations, excluding extra diagnostics at save time |
| `retraction_attempts`, `retraction_newton_iterations`, `guard_checks` | Cumulative work for constraint restoration and crossing checks |
| `elapsed_seconds` | Wall time since initialization |
| `birth_radius`, `death_radius` | Birth and death radii of a finite degree-one class |
| `max_persistence` | Longest lifetime in the frame |
| `total_persistence` | Sum of finite lifetimes |
| `l2_persistence` | $L^2$ norm of the lifetime vector |
| `persistence_entropy` | Entropy of lifetime proportions |
| `normalized_persistence_entropy` | Normalized value $H/\log n$ |
| `bottleneck_from_initial` | Bottleneck distance from frame zero |
| `wasserstein_from_initial` | `persim` 1-Wasserstein matching cost from frame zero |

See [PH metrics](persistence-metrics.md) for formulas, units, empty diagrams, ground norms and sources. Other Wasserstein conventions may differ from `wasserstein_from_initial`.

`pairs_over_0_005` uses a fixed exploratory threshold. It has no significance level or topological decision rule. Entropy and diagram distances are descriptive and do not identify knot type on their own.

## Reading the plots

The [report](numerical-results.md) shows energy divided by its initial value and bottleneck distance for each input. The video pairs each 3D polygon with the diagram at the same instant.

Select a frame in the local viewer to inspect that pair. Axis limits and point color scales stay fixed across the dataset. History plots align clearance, energy and PH statistics on a common axis.

Point-cloud PH shows how multiscale patterns in vertex positions change during deformation. It cannot by itself classify the knot or recover a topological invariant of the continuous curve. Evidence for preservation comes from the invertible map or the crossing checks.

## Study output

`make numerical-study` adds `study.csv` to the per-condition files. Besides attempts it records energy and gradient evaluations, Newton iterations, crossing checks and wall time, so readers can compare computational budgets at a common iteration cap. For `shape_rms_to_reference`, normalize both final polygons to unit length and take the same number of equal-arclength samples. Minimize RMS distance over translation, proper rotation by the [Kabsch algorithm](https://doi.org/10.1107/S0567739478001680), cyclic starting point and direction of traversal. Reflections are excluded.
