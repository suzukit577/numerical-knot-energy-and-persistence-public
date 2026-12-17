# Initial shapes

[日本語](ja/input-data.md) · [Documentation](README.md)

Start from a built-in lattice knot, a grid diagram, a parametric curve, a general torus knot or a file of cyclically ordered vertices. See [commands](getting-started.md) and [outputs](data-analysis.md).

## Built-in lattice knots

Two starting shapes come from numerical experiments in the author's master's thesis.

| Name | Vertices | Starting polygon |
| --- | ---: | --- |
| `trefoil` | 34 | Trefoil on the simple cubic lattice |
| `figure-eight` | 44 | Figure-eight on the simple cubic lattice |

Every vertex lies in $\mathbb{Z}^3$. Consecutive vertices, including the last and first, differ by a unit vector along a coordinate axis. Compile-time and numerical checks verify this condition. The source contains the initial vertex lists needed for reproduction, without the large intermediate trajectories.

```sh
.venv/bin/python analysis/run_knot_energy_flow.py \
  output/analysis/lattice-energy-flow \
  --lattice trefoil \
  --lattice figure-eight
```

Set `LABEL=NAME` to give a shape a different output name, as in `--lattice thesis-trefoil=trefoil`.

### Subdividing the same polygon

Append `@FACTOR` to divide every edge into the same number of pieces. Bisecting or trisecting the trefoil's 34 edges yields 68 or 102 vertices respectively.

```sh
.venv/bin/python analysis/run_knot_energy_flow.py \
  output/analysis/trefoil-resolution \
  --lattice trefoil-n34=trefoil \
  --lattice trefoil-n68=trefoil@2 \
  --lattice trefoil-n102=trefoil@3
```

Equal spacing on each original segment preserves the polygonal image and knot type. The vertex cloud and discrete energy change, isolating the effect of sampling density while keeping the shape fixed. Factors range from 1 to 32 with at most 2,000 vertices after subdivision. `results.json` records `subdivision` for each input.

## Lattice knots from grid diagrams

A grid diagram places $2N$ marks on an $N\times N$ grid, exactly two per row and column. Join each pair horizontally in a row and vertically in a column. At crossings the vertical segment passes over the horizontal segment.

Place horizontal segments at $z=0$, vertical segments at $z=1$ and connect the layers at marked sites. Dividing long segments into unit edges gives a closed equilateral polygon on the same simple cubic lattice as `LatticeKnot`. The constructor checks row and column counts, degree two at every vertex and a single cycle.

The four built-in inputs have the following vertex counts after expansion into three dimensions.

| Name | Grid size | Vertices |
| --- | ---: | ---: |
| `5_2` | 7 | 54 |
| `6_1` | 8 | 64 |
| `6_2` | 8 | 72 |
| `6_3` | 8 | 74 |

```sh
.venv/bin/python analysis/run_knot_energy_flow.py \
  output/analysis/grid-family \
  --grid 5_2 \
  --grid 6_1 \
  --grid 6_2 \
  --grid 6_3
```

Aliases such as `--grid six-two=6_2` are allowed. Each run saves the source URL in `results.json`. Knot labels come from the source table. This code does not independently certify them with an invariant.

### Source of the coordinates

All four entries originate in [KnotInfo](https://knotinfo.org/) by C. Livingston and A. H. Moore. The following procedure used Sebastian Oehms’ [database-knotinfo 2026.12.7](https://pypi.org/project/database-knotinfo/2026.12.7/) on December 17, 2026.

1. Download `database_knotinfo-2026.12.7-py3-none-any.whl` from the release page without credentials. Verify SHA-256 `802649cfb8cb3b95722ca687a5e9adb0689cbae432cdb3729af787fb5c63665d`.
2. Open the wheel as a ZIP archive. Read `database_knotinfo/csv_data/knotinfo_data_complete.csv` with a vertical bar as the delimiter. For each `name` in the table above, select the `grid_notation` field.
3. Keep the one-based coordinates in their original order as integer pairs in the [C++ definitions](../numerics/knot_energy_flow/grid_diagram.cpp). The repository excludes the wheel and CSV. Ordinary runs need no download.

The distribution lists GPL and includes the same [GPL version 3](../LICENSE) text as this repository. This provenance applies to those numbers. It does not establish permission to redistribute KnotInfo illustrations or other tables under the same terms. Different grids for a given knot can change both coordinates and vertex count. Check the source and subdivision in `results.json` before comparing runs.

Use `--grid six-two-dense=6_2@2` to subdivide grid edges. The three-dimensional lattice cycle is fixed before subdivision, preserving crossing order.

## Parametric curves and torus knots

The implementation provides six presets.

| Name | Curve |
| --- | --- |
| `unknot` | Unit circle (reference unknot) |
| `trefoil` | Torus knot $T(2,3)$ |
| `figure-eight` | Parametric figure-eight knot |
| `cinquefoil` | Torus knot $T(2,5)$ |
| `septfoil` | Torus knot $T(2,7)$ |
| `torus-3-4` | Torus knot $T(3,4)$ |

Use `--torus LABEL=P,Q` for coprime integers $2\le p,q\le32$. Noncoprime pairs describe multicomponent links and are rejected.

```sh
.venv/bin/python analysis/run_knot_energy_flow.py \
  output/analysis/torus-family \
  --torus torus-3-5=3,5 \
  --torus torus-4-5=4,5
```

The curves and torus options supply demonstration and regression inputs. The optimizer does not depend on their names. Select `--curve trefoil --curve figure-eight` explicitly to replace the corresponding lattice inputs with parametric curves.

Add `--curve unknot` to include the circle as a reference. Omitting it by default preserves the original experiment set and runtime.

Pass a cyclic vertex list with `--input LABEL=PATH`. Repeat the option to add more files.

```sh
.venv/bin/python analysis/run_knot_energy_flow.py \
  output/analysis/custom-energy-flow \
  --input sample=data/my-polygon.txt \
  --frames 21 --steps-per-frame 5 --exponent 2
```

You can compare lattice knots, grids, built-in curves, torus knots and external files in one experiment.

```sh
.venv/bin/python analysis/run_knot_energy_flow.py \
  output/analysis/mixed-energy-flow \
  --lattice trefoil-lattice=trefoil \
  --grid twist-knot=5_2 \
  --curve trefoil \
  --torus torus-3-5=3,5 \
  --input candidate=data/candidate.csv
```

Each `LABEL` identifies an output directory and a dashboard entry. Use only letters, digits, periods, underscores and hyphens. Labels must be unique within the run.

## Vertex files

Write one `x y z` triple per line using whitespace or commas. The reader skips blank lines and everything after `#`.

```text
# List vertices in traversal order
1.0, 0.0, 0.0
0.8, 0.4, 0.1
0.3, 0.7, 0.2
```

Supply 16 to 2,000 vertices. The last vertex connects automatically to the first, so omit a repeated endpoint. The reader respects the given order without inferring connectivity or sorting by nearest neighbor.

The experiment copies the input to `input-points.txt` and C++ reads that snapshot. Editing the original later does not affect its association with the result. Check redistribution rights before publishing any input file.

## Preprocessing

The following steps produce frame zero.

1. Connect vertices in order and join the last to the first.
2. Translate the first vertex to the origin and scale uniformly by a positive factor to unit total length.
3. Alternate edge normalization and subtraction of the mean edge to obtain a closed equilateral polygon with edge length `1/N`.
4. For each projection compare clearance and maximum vertex displacement to check for a positive lower bound along the interpolation.
5. Save the feasible equilateral polygon as frame zero and begin energy descent and point-cloud PH.

Translation and positive uniform scaling preserve knot type. Equalization changes the shape, so the solver checks each transition. It stops if the input already intersects itself or it cannot establish a positive numerical clearance bound during equalization.

Built-in lattice polygons and grids remain closed and equilateral after subdivision. Their initialization requires only translation and positive uniform scaling.

## Limitations

`LABEL` identifies a run without certifying knot type. The input reader neither identifies the knot nor resamples the supplied vertices. Strongly uneven spacing can require large corrections during equalization and cause a safety check to stop the run.

By default, PH uses the vertex set at each frame. It does not recover the entire polygon. Match vertex count, sampling locations and length normalization when comparing persistence diagrams.
