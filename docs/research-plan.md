# Research question and validation plan

[日本語](ja/research-plan.md) · [Documentation](README.md)

Plan updated December 28, 2026

This plan specifies what to compare in the bundled examples and when to proceed. The model pages define the formulas and conventions. See [numerical results](numerical-results.md) for measurements and [output data](data-analysis.md) for file formats.

## Research question

As knot energy decreases under crossing checks, how do shape and point-cloud persistent homology (PH) change? Which observations depend on the starting shape, discretization, optimizer or PH sample?

Measure energy decrease, distance between final shapes and distance between diagrams separately. Meeting a stopping criterion proves neither local nor global minimality. Finite-precision crossing checks give numerical evidence without formally certifying knot type.

## Sequence of comparisons

| Stage | Question | Evidence | Next question |
| --- | --- | --- | --- |
| 1. Inputs and measurements | Which shapes, constraints and scales are fixed? | [Inputs](input-data.md), [energy](scholtes-mobius-energy.md), [optimization](manifold-optimization.md), [PH](persistence-metrics.md) | What happens along one controlled path? |
| 2. Trajectory | How does PH change as energy falls? | [Examples and video](numerical-results.md). Distinguish fixed budgets from the gradient stop in the video. | Does this persist across starting shapes? |
| 3. Starting shapes | How much do final shape, energy and PH vary within one knot type? | [Multistart results](numerical-results.md#sensitivity-to-the-starting-shape), final gradients and clearance bounds | Can we separate finite budgets from discretization effects? |
| 4. Numerical settings | What persists across resolutions, optimizers and PH sample counts? | `make numerical-study` runs the comparison. A systematic interpretation is pending. | Which observations reproduce, and which explanations remain indistinguishable? |

In the bundled examples the largest energy decrease and the largest diagram displacement occur for different knots. This motivates separate measurements. It proves neither general nonmonotonicity nor a law by knot type. The results page records values, inputs and stopping reasons.

## Controls to fix in advance

- Record shape, total length, objective, exponent, constraints, tolerances, stopping rule and budget. Avoid ranking absolute values across different objectives.
- Separate progress at a fixed trial count from endpoints at a shared stopping criterion. Report gradients, acceptances, rejections, termination and clearance, including incomplete descent and guard stops.
- Set the polygon resolution independently of the PH sample count. Distinguish vertex-cloud persistence from properties of the entire polygon.
- Specify metrics, normalization and comparison times in advance. Distinguish distance from the initial diagram, distance between final diagrams and distance between shapes.
- Fix one baseline before varying more factors. Changing input shape, resolution, optimizer and PH sampling all at once cannot attribute a difference to any single cause.

## Tasks and completion criteria

| Task | Prerequisites | Status | Completion criterion |
| --- | --- | --- | --- |
| N1. Document controls | Existing results, models and stopping rules | Examples documented. A study-wide comparison table is pending. | Separate fixed budgets from threshold stops. Link each result to settings, metrics and limitations. |
| N2. Compare starting shapes | N1, fixed deformation family and stopping rules | [Figure-eight replay](figure-eight-stopping.md) completed for 27 runs at three resolutions. Two starts failed at 96 vertices. | Interpret endpoints together with gradients, clearances and stopping reasons. Unfinished descent cannot establish distinct local minima. |
| N3. Separate discretization and analysis effects | N1 and N2, fixed grid and budget | Figure-eight budget and resolution grid complete through 64 vertices. Independent PH sampling and optimizer comparisons remain open. | Tabulate vertex counts, optimizers and PH samples separately. Report failures, rejections and cost. |
| N4. Establish scope | Results from N1–N3 | Pending | Distinguish shared, conditional and inconclusive observations. Link conclusions to measurements. |

A comparison can be complete even when trends differ. Report the matched conditions, where observations reproduce and what remains uncertain. Update this table and its links as results become available.

## Scope of the implementation

C++ handles geometry, energies and constrained steps. Python and HomCloud compute and summarize point-cloud PH. The local viewer aligns shapes and metrics by frame. Add tools only to address observed errors, runtime costs or barriers to comparison.

The plan covers the numerical experiments here. Unpublished theory and thesis material stay outside it. The [survey](technical-survey.md) relates the implementation to published formulations. Current results do not establish machine certification of knot type, interval guarantees, continuous-energy convergence or minimality.
