# Bundled examples

[日本語](../docs/ja/examples.md) · [Documentation](../docs/README.md)

These runs predate the first public release. The commit IDs recorded in the output cannot be resolved in the public repository. None of the runs used the four grid diagrams replaced for publication. To repeat the experiments, follow the [setup guide](../docs/getting-started.md).

The small datasets let you explore the report on GitHub and the local dashboard without running the solver. Most examples use standard parametrizations. To reproduce the deterministic runs, use the same platform, lockfile and C++ build settings. Different math libraries may give slightly different results in the least significant bits.

## Experimental conditions

- `deformation/` contains invertible deformations of the trefoil and figure-eight knots, with 32 vertices and 9 frames each.
- `scholtes-flow/` uses Scholtes’ discrete Möbius energy for the trefoil, figure-eight and cinquefoil, with 32 vertices and 9 frames each.
- `fukuhara-flow/` uses a Fukuhara-type energy with `a = 3` for the same three knots, with 32 vertices and 9 frames each.
- `multistart/` uses Scholtes’ discrete Möbius energy from three starting shapes per knot for the trefoil, figure-eight and cinquefoil, with 32 vertices and 9 frames per run.
- `lattice-flow/` supplies the README animation. The solver starts from a 34-vertex lattice trefoil and minimizes the Fukuhara-type energy with `a = 3` until the projected gradient norm reaches the stopping threshold.
- Each energy run has unit total length. The solver attempts two updates between saved frames in the comparison runs and five in `lattice-flow/`.
- For persistent homology (PH), HomCloud computes the unweighted alpha filtration over $\mathbb{F}_2$ in dimension one, with radius as the filtration parameter.

Run the following commands to generate the complete output.

```sh
make python-setup numerics

make knot-deformation \
  DEFORMATION_OUTPUT=output/analysis/example-deformation \
  DEFORMATION_POINTS=32 DEFORMATION_FRAMES=9

.venv/bin/python analysis/run_knot_energy_flow.py \
  output/analysis/example-scholtes \
  --curve trefoil --curve figure-eight --curve cinquefoil \
  --points 32 --frames 9 --steps-per-frame 2 \
  --energy scholtes --exponent 2

.venv/bin/python analysis/run_knot_energy_flow.py \
  output/analysis/example-fukuhara \
  --curve trefoil --curve figure-eight --curve cinquefoil \
  --points 32 --frames 9 --steps-per-frame 2 \
  --energy fukuhara --exponent 3 --gradient-tolerance 1e-8

make multistart \
  MULTISTART_OUTPUT=output/analysis/example-multistart \
  MULTISTART_POINTS=32 MULTISTART_STARTS=3 \
  MULTISTART_FRAMES=9 MULTISTART_STEPS=2

.venv/bin/python analysis/run_knot_energy_flow.py \
  output/analysis/example-lattice-flow \
  --lattice trefoil \
  --frames 201 --steps-per-frame 5 \
  --energy fukuhara --exponent 3 \
  --gradient-tolerance 0.1

make repository-report
```

## Files in the repository

Each experiment includes `results.json` and a set of `trajectory.csv`, `summary.csv` and `pairs.csv` files per knot. The multistart comparison also includes the initial points, the same three CSV files for each run and a summary of the endpoints. Rerunning the experiments generates the HomCloud binary diagrams and per-frame metadata. We omit these files from Git to keep the examples small and avoid embedding paths specific to the original machine.

In all 16 energy runs the objective decreased overall, and every lower bound on clearance during interpolation was positive. The [numerical results](../docs/numerical-results.md) give the values for these runs. The examples cannot establish how the methods compare across knots, discretizations or energies in general.
