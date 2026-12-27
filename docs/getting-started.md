# Setup and experiments

[日本語](ja/getting-started.md) · [Documentation](README.md)

Start with a local build, run a numerical experiment and inspect its results in a static report or the local dashboard. See [Scholtes’ energy](scholtes-mobius-energy.md), [Fukuhara-type energy](fukuhara-type-energy.md), [input shapes](input-data.md) and [output formats](data-analysis.md).

## Requirements

- Python 3.11 or later
- [uv](https://docs.astral.sh/uv/)
- `make`
- A C++20 compiler and Git to rerun the numerical experiments
- Node.js 22.12 or later and npm for the [dashboard](web-dashboard.md)

To view the bundled runs, skip to the [dashboard](#dashboard). To generate results, work in a Git clone. Saving results requires a commit ID, which a source archive lacks. Untracked sources can affect a build, so `git_dirty` is true if tracked files have changed or there are untracked files outside the ignore rules.

The project stores Python packages in `.venv/`, caches in `.cache/` and Eigen and native HomCloud dependencies in `.native-env/`. The first build downloads the official Eigen 3.4.0 archive and verifies its pinned SHA-256. On macOS it also builds GMP and MPFR locally. System Python and shell settings remain unchanged.

Only the TikZ diagrams need Tectonic and `pdftocairo`. With both installed, run `make docs-figures` to render the sources in `docs/figures/` to SVG in `docs/assets/`.

## First build

```sh
make python-setup numerics
make check-analysis
```

`make check-analysis` covers the following cases.

- C++ generators and Eigen gradients for both energies
- The 34-vertex trefoil, 44-vertex figure-eight and four grid inputs
- Tangent projection, local retraction and initial edge equalization for closed polygons
- Energy decrease, edge length errors and lower bounds on nonadjacent edge clearance
- General torus knots, grids and named external vertex lists
- Scholtes descent from ambient-isotopic starts and distances between final diagrams
- Framewise PH with HomCloud
- An isometric reduction of a planar circle in $\mathbb{R}^3$ to intrinsic dimension two
- The known degree-one pair of three points on a circle and its radius convention
- Projected gradient stopping, iteration limits and recorded termination reasons
- Shape distance modulo rigid motion, cyclic shift and traversal direction

## Generate examples

```sh
make knot-deformation
make knot-energy-flow
```

Default outputs go to `output/analysis/deformation-local` and `output/analysis/energy-flow-local`. The command stops if the directory exists. Choose a fresh destination for each run.

```sh
make knot-energy-flow \
  ENERGY_FLOW_OUTPUT=output/analysis/energy-flow-n48 \
  ENERGY_FLOW_POINTS=48 \
  ENERGY_FLOW_FRAMES=31 \
  ENERGY_FLOW_STEPS=5 \
  ENERGY_FLOW_MODEL=fukuhara \
  ENERGY_FLOW_EXPONENT=2
```

The example above switches from the default Scholtes energy with exponent 2 to the Fukuhara-type objective. Without overrides, Make uses lattice inputs for the trefoil (34 vertices) and figure-eight (44), plus parametric curves for the cinquefoil, septfoil and $T(3, 4)$. `ENERGY_FLOW_POINTS` affects only parametric inputs.

`ENERGY_FLOW_FRAMES` caps the number of saved frames. `ENERGY_FLOW_STEPS` counts trials per interval. Reaching the gradient threshold or temperature floor, or failing a search, saves the terminal frame and stops early. The budget `(FRAMES - 1) × STEPS` limits work without certifying convergence.

## Compare starting shapes

Run Scholtes descent from several invertible linear images of the same polygon.

```sh
make multistart
```

The defaults compare the trefoil, figure-eight and cinquefoil using three starts per knot, 32 vertices, nine frames and two trials per interval. Open `report.md` and `multistart-comparison.svg` in `output/analysis/multistart-local`. Choose a fresh directory when changing settings.

```sh
make multistart \
  MULTISTART_OUTPUT=output/analysis/multistart-n48 \
  MULTISTART_POINTS=48 \
  MULTISTART_STARTS=5 \
  MULTISTART_FRAMES=21 \
  MULTISTART_STEPS=5
```

Each start comes from a continuous family of positive-determinant maps applied to the same arclength sample. During equalization and descent every update checks nonadjacent edge clearance. Finite comparisons cannot establish convergence to a local minimum or count distinct limits.

## Resolution, optimizers and PH sampling

```sh
make numerical-study
```

The default study crosses 24, 32 and 48 vertices with steepest descent, nonlinear conjugate gradients and simulated annealing on the trefoil. PH uses 48 equally spaced arclength samples in every case. `study.csv` records termination, attempts, acceptance rate, energy and gradient evaluations, Newton iterations for retraction, crossing checks, elapsed time, energy, clearance, PH metrics and shape distance from a reference endpoint.

Add `--optimizer fixed-step` for a historical comparison. The C++ solver still retracts locally and checks crossings, so this does not reproduce the earlier C experiment exactly.

A single run accepts the same four choices via `--optimizer`. Use `--relative-gradient-tolerance` to stop relative to the initial gradient. In addition to a seed and cooling schedule, annealing accepts `--initial-temperature-scale` to calibrate the initial temperature from pilot energy changes. Both optional adjustments are off by default.

```sh
.venv/bin/python analysis/run_knot_energy_flow.py \
  output/analysis/annealing-trefoil \
  --curve trefoil \
  --optimizer simulated-annealing \
  --random-seed 1729 \
  --initial-temperature 1 \
  --cooling-rate 0.995 \
  --minimum-temperature 1e-8 \
  --annealing-displacement-fraction 0.02
```

## GitHub reports

Regenerate the comparison SVGs, animated GIF, H.264 MP4 and numerical tables from the bundled data.

```sh
make repository-report
```

Shared media go to `docs/assets/`. The same runs populate both README summaries and the [English](numerical-results.md) and [Japanese](ja/numerical-results.md) reports. Each language uses its own `report.toml`. Run `make check-report` to compare regenerated text and SVG files. The GIF plays inline on GitHub and links to the MP4.

## Supply a closed polygon

Write one `x y z` triple per line and give the file a label with `--input`.

```sh
sh scripts/analysis-env.sh .venv/bin/python analysis/run_knot_energy_flow.py \
  output/analysis/custom-energy-flow \
  --input sample=data/my-polygon.txt \
  --frames 21 \
  --steps-per-frame 5 \
  --gradient-tolerance 1e-8 \
  --ph-points 64 \
  --exponent 2
```

For coprime $p,q$ add the torus knot $T(p,q)$ with `--torus LABEL=P,Q`.

```sh
.venv/bin/python analysis/run_knot_energy_flow.py \
  output/analysis/torus-comparison \
  --torus torus-3-5=3,5 \
  --torus torus-4-5=4,5 \
  --energy scholtes --exponent 2
```

Use the built-in grids to include examples beyond torus knots.

```sh
.venv/bin/python analysis/run_knot_energy_flow.py \
  output/analysis/grid-comparison \
  --grid 5_2 --grid 6_1 --grid 6_2 --grid 6_3
```

To vary the vertex count on one lattice knot, append `@` and the number of subedges per edge.

```sh
.venv/bin/python analysis/run_knot_energy_flow.py \
  output/analysis/trefoil-resolution \
  --lattice trefoil-n34=trefoil \
  --lattice trefoil-n68=trefoil@2 \
  --lattice trefoil-n102=trefoil@3
```

Combine `--input`, `--lattice`, `--grid`, `--curve` and `--torus` in one experiment. Omitting all five selects two lattice inputs and three parametric curves. `--points` applies only to parametric curves and `--torus`. Lattice, grid and external inputs determine their own vertex counts.

Add `--curve unknot` explicitly to include the circle. It is outside the default five.

Run the native solver directly with an external polygon.

```sh
.build/numerics/knot-energy-flow points data/my-polygon.txt 21 5 scholtes 2 > trajectory.csv
```

For a lattice input, use the lattice mode.

```sh
.build/numerics/knot-energy-flow lattice trefoil 21 5 fukuhara 3 > trajectory.csv
```

For a grid diagram, use the grid mode.

```sh
.build/numerics/knot-energy-flow grid 6_2 21 5 fukuhara 3 > trajectory.csv
```

Use the dedicated subdivision mode to pass a factor directly to C++.

```sh
.build/numerics/knot-energy-flow \
  lattice-subdivided trefoil 2 21 5 fukuhara 3 > trajectory.csv
```

The native commands write deformation CSV only. Use the Python runner for PH and `results.json`. See [input shapes](input-data.md) for file syntax and preprocessing.

## Dashboard

```sh
make dashboard
```

Open [the local viewer](http://127.0.0.1:8501) to browse `examples/`. The server listens only on loopback.

To view new results, specify the data directories at startup as shown below. Restart with new settings to change directories. The browser cannot supply arbitrary paths.

```sh
make dashboard \
  DEFORMATION_DATA=output/analysis/deformation-local \
  ENERGY_FLOW_DATA=output/analysis/custom-energy-flow
```

To check the presentation layer, prepare the input data and run `make check-dashboard`.

## Development commands

```sh
make hooks-setup
make format
make format-check
make check-security
```

Use Ruff for Python, clang-format for C++ and shfmt for shell scripts. `make check-security` audits locked Python dependencies, runs static analysis and executes C++ tests with ASan and UBSan. Module length prompts review. Split geometry, objectives, constraints, search, I/O, plotting or orchestration when dependencies, lifetimes, tests or reasons to change differ. Keep algorithms near their invariants so the control flow remains clear.

On 2026-12-27, the audit flagged [Pillow 13.0.0](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9) for a crash in ImageMath integer division and remainder operations. PyPI had no patched release. The [analysis check](../scripts/check-analysis.py) renders a three-frame GIF from a trefoil run and fails if that path uses ImageMath binary operations. Once a patched version is available, update the `analysis` group in `pyproject.toml` and `uv.lock`, then rerun `make check-analysis` and `make check-security`.

The [audit check](../scripts/check_dependency_audit.py) reports only `CVE-2026-137940` in Pillow 13.0.0 as a warning. This exception applies through January 31, 2027 (Japan time) and ends earlier if `pip-audit` lists a fixed version for that finding. Any other finding or an incomplete audit fails the check.

## Reruns and recovery

See [data handling](data-engineering-practice.md) for updates, partial failures and completion checks.
