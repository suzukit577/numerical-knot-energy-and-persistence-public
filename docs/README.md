# Documentation

[日本語](ja/index.md) · [Project overview](../README.md)

Each experiment starts from a polygonal knot. The solver reduces its energy while checking for possible self-intersections. At each saved frame, we compute persistent homology (PH) on a point cloud and compare changes in the diagram with changes in the curve. The [architecture diagram](architecture.md) shows the steps and the data they exchange.

## Where to start

1. Read the [overview](../README.md) for the research question, an annotated animation and the limits of the numerical checks.
2. Compare the [numerical results](numerical-results.md) and experimental conditions for the bundled examples.
3. Follow the [technical survey](technical-survey.md) to the definitions and original papers.
4. Use the [setup guide](getting-started.md) to run an experiment locally.

The [figure-eight follow-up](figure-eight-stopping.md) separates runs that used their iteration budget from those that could no longer take a step.

The [research plan](research-plan.md) connects the initial observations to the proposed comparisons and lists their status and completion criteria.

## Models and measurements

- [Scholtes’ discrete Möbius energy](scholtes-mobius-energy.md) covers the original definition, the formula used here and its scope.
- [Fukuhara-type energy](fukuhara-type-energy.md) gives the source, objective, gradient and scale conventions.
- [Optimization on closed equilateral polygons](manifold-optimization.md) describes the configuration space, tangent space, retraction, three optimization methods and checks for preserving knot type.
- [Persistence metrics](persistence-metrics.md) defines persistent entropy, total persistence, bottleneck distance and the Wasserstein matching cost, with references.

## Reproducing the examples

- [Getting started](getting-started.md) covers installation, checks, computations and starting the dashboard.
- [Initial shapes](input-data.md) describes lattice knots, grid diagrams, parametrized curves, general torus knots and custom vertex sequences.
- [Bundled examples](../examples/README.md) lists the settings and commands used to regenerate each dataset.
- [Local dashboard](web-dashboard.md) explains the views, API, storage locations and verification steps.

## Implementation and output

- [Architecture](architecture.md) traces the data flow across C++, Python and the front end.
- [Module guide](module-guide.md) maps source files to their responsibilities.
- [Output formats](data-analysis.md) explains the CSV columns, JSON fields and plots.
- [Saving, rerunning and recovering experiments](data-engineering-practice.md) covers data contracts and tests with synthetic inputs.

## Development

The [project history](project-history.md) summarizes the major design changes. See [Contributing](../CONTRIBUTING.md) for code, documentation and testing conventions.

See the [implementation policy](../AGENTS.md), [review criteria](../REVIEW.md) and [Claude Code review instructions](../CLAUDE.md).
