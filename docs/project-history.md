# Development history

[日本語](ja/project-history.md) · [Documentation](README.md)

The following changes explain how the current experiments and implementation took shape.

## Origins

The author studied knot energy and persistent homology during a master's degree and wrote the C code for the numerical experiments in the technical report. The current project rebuilds the solver in C++ and PH analysis and visualization in Python using published formulations. Its aim is to compare deformations that preserve knot type with changes in point-cloud PH across inputs and objectives in a common format. The public material covers finite-precision code, reproducible small examples and implementation checks. It excludes the thesis, unpublished research notes and institutional materials.

## Major changes

### First numerical workflow

The first version combined polygonal sampling, Fukuhara-type energy, deformation, degree-one PH, data generation and a Streamlit viewer. Bundled examples were kept small with documented inputs and generation steps.

### Constrained optimization

The manifold formulation made the configuration space, tangent projection, constraint restoration and backtracking explicit. Separate checks cover energy decrease, equal lengths, nonadjacent edge distance and crossings.

### Separating the implementation

Distinct classes for vectors, geometry, energy, equilateral polygons, optimization and crossing detection made objectives, constraints, updates and rejection criteria independently testable. Custom geometry and optimization moved to C++20. Python retained PH, aggregation and plotting.

### External polygons

The trefoil and figure-eight remained convenient examples while the optimizer gained support for arbitrary ordered vertices. External inputs follow the same normalization, edge equalization, monitoring and PH procedure as built-in curves. Each experiment saves a copy of the input it used.

### Restoring the thesis lattice inputs

The first version sampled both the trefoil and figure-eight parametrically. The author checked the original simple cubic lattice coordinates from the thesis and added the 34-vertex trefoil and 44-vertex figure-eight as the default inputs for these two knots. The parametric alternatives remain available explicitly.

### More models and measurements

New presets included the unknot, cinquefoil, septfoil and $T(3, 4)$, along with general torus knots $T(p, q)$ for coprime $p, q$. The unknot is an optional reference. Scholtes’ discrete Möbius energy became the default. Both that objective and the Fukuhara-type alternative use gradients checked by finite differences, common constraints and the same crossing tests.

A grid reader converts published notation into three-dimensional unit lattice cycles for examples beyond torus knots. The built-in $5_2,6_1,6_2,6_3$ inputs undergo row, column, connectivity, unit-edge and positive-clearance checks.

Equal subdivision of lattice edges increases vertex count without changing the polygonal image. This isolates the effect of sampling density from initial shape.

New PH summaries included $L^2$ persistence, entropy, bottleneck distance and Wasserstein matching cost from the initial diagram. GIF and H.264 videos synchronize shapes with diagrams, and SVGs compare energies directly on GitHub. The [local frame viewer](web-dashboard.md) later moved to React, TypeScript and FastAPI.

### Stopping criteria and comparisons

A comparison with the original C code and thesis distinguished projected-gradient stopping from exhausting the iteration budget. Results now record thresholds, attempts, accepted steps and termination reasons. A local retraction makes it possible to compare steepest descent, PR+ nonlinear conjugate gradients and monitored annealing on the same manifold. Options include fixed steps, different resolutions and independent PH sample counts.

To compare endpoints of different resolutions, normalize total length and arclength sample count, then compute Procrustes RMS distance modulo rigid motion, cyclic shift and traversal direction. CI also checks known dependency vulnerabilities, Python static analysis, C++ memory safety and undefined behavior.

### Public scope

The overview, mathematical details, commands and formats became separate documents. The first public release distinguishes cited results, implementation choices, numerical observations and open questions.

## Git history

The public history starts with a single reviewed snapshot. Earlier development commits remain private. Subsequent changes appear as ordinary commits.
