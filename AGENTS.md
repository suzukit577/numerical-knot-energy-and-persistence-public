# Repository agent policy

[日本語](docs/ja/AGENTS.md)

## Purpose

This personal project studies energy descent for polygonal knots and the persistent homology of point clouds. Keep the computations, numerical checks and visualizations reproducible.

## Read first

Start with the [README](README.md), [contributing guide](CONTRIBUTING.md) and [documentation index](docs/README.md). Consult the relevant material for each change.

- Prior work and comparisons with published results are covered in the [technical survey](docs/technical-survey.md).
- For numerical models, read about [Scholtes' discrete Möbius energy](docs/scholtes-mobius-energy.md), [Fukuhara-type energy](docs/fukuhara-type-energy.md) and [optimization on closed equilateral polygons](docs/manifold-optimization.md).
- Check the [output formats](docs/data-analysis.md) before changing the data layout and the [architecture](docs/architecture.md) before moving responsibilities.
- For reviews, follow [REVIEW.md](REVIEW.md).

## Implementation

Follow the [pinned Karpathy Guidelines](https://github.com/multica-ai/andrej-karpathy-skills/blob/64723a49ea6117894304eb491f0d32a60570bf45/skills/karpathy-guidelines/SKILL.md) directly. Keep their full text outside this repository.

- Check the current code, mathematical assumptions, inputs, outputs and verification procedure before editing.
- Use the smallest change that meets the requirement. Avoid speculative abstractions, extra dependencies and unrelated formatting, moves, renaming or refactoring.
- Define observable acceptance criteria. Separate checks performed from unresolved questions.
- The owner decides on irreversible changes, publication scope, external services, spending and changes to research claims.

## Mathematical and numerical claims

- Distinguish definitions, assumptions, established results, original derivations, numerical observations and open questions.
- Specify the objective function, domain, constraints, normalization, units, boundary conditions and discretization.
- Finite-precision checks and finite samples cannot establish a general theorem, formal certification or guarantee of convergence.
- Check how implementation changes affect energy decrease, equal edge lengths, distances between nonadjacent edges, self-intersection tests and persistent homology (PH) conventions.
- Attribute published models and distinguish their definitions from the discretization, projection and update rules used here.

## Code and documentation

- Use project, study, implementation or system when referring to this work and its outputs. Avoid product terminology. Preserve formal external names and mathematical terms such as Cartesian product.
- Use C++20 for numerical geometry and optimization. Use Python for PH, summaries and visualization.
- Treat module length as a weak signal of complexity. Under 300 lines is typical and 300–500 is acceptable for a cohesive module. At 500–700, check responsibilities when branches, dependencies, state or reasons for change multiply. At 700–1000, weigh natural boundaries against the cost of moving between files. Consider splitting above 1000 unless there is a reason to keep a single algorithm, generated code or declarative data together. Never split a module or report a finding based on length alone.
- Split at boundaries that change for different reasons, such as domain concepts, integrations, persistence, standalone algorithms, dependencies, lifecycles, security and tests. Keep related computations and invariants together. Avoid pass-through modules and single-use factories, interfaces and wrappers.
- Write Python docstrings and inline comments in English. Use English for explanatory C++ comments by default. Document formulas, units, invariants and reasons for design choices. Open each module with its purpose and its boundaries with adjacent modules.
- Use the README as the public entry point and `docs/README.md` as the index. Use English by default in public documents, the UI and CLI. Put Japanese documents in `docs/ja/`. Check reciprocal links, formulas, conditions, evidence, limitations and consistency with generated reports. Update the index and references when adding or moving documents.
- Use GitHub's `$...$` and fenced `math` blocks. In Japanese text, separate Latin abbreviations, numbers, inline code and inline math with a space, except at punctuation, parentheses and natural compound boundaries.
- Keep small reproducible calculations in `examples/`. For external data, document the provider, URL, acquisition steps, version, storage location, tracking rules and redistribution limits in the README.

### Reviewing abstractions and module boundaries

- Reassess existing responsibilities on each implementation change. Choose `KEEP`, `MERGE` or `SPLIT` based on domain concepts, reasons for change, dependency direction, state and lifecycles, invariants, safety boundaries and tests.
- Name types and modules for properties they actually enforce. Avoid implying guarantees that callers must check or that exist only as future goals.
- Use a base class or interface when multiple implementations exist or when a boundary such as an external integration, security control or topology guard needs isolation. Prefer a concrete class when the only other reason is a possible future replacement.
- Use classes for state, lifecycles, invariants and consistency across operations. Avoid thin wrappers for one-off stateless transformations.
- Limit CLI code to argument handling and serialization. Keep formulas, domain models, deformations, optimization and PH metrics in the implementation. If several runners repeat a multistep process and its state transitions, consolidate the lifecycle in a shared class.
- Before changing an abstraction, use `rg` to check callers, tests and documentation. Confirm that interfaces, wrappers, functions or imports are unused before removing them.
- Compare the CLI, CSV and JSON schemas, formulas and numerical invariants before and after boundary changes. Report any differences, even those limited to the least significant digits of floating-point values.
- Update `docs/architecture.md` and `docs/module-guide.md` with the change. Describe only implemented extension points.

## Local information

Use repository code, mathematical models, API contracts, data schemas, tests and design documents to verify behavior. Keep local agent settings and external private information out of implementation decisions and tracked files. Inspect the staged diff before committing. Exclude credentials, personal paths and identifiers, employer or client information and unapproved private material.

## Implementation and independent review

Codex implements changes, Claude Code reviews independently and the owner makes final decisions. Use requirements, repository contents, diffs and test or evaluation results as evidence. Verify the implementer's claims independently.

Follow [the review policy](REVIEW.md). Reviewers leave project files unchanged unless the owner explicitly requests fixes. Codex classifies each finding as `VALID`, `PARTIALLY_VALID` or `INVALID` and addresses only confirmed issues.

Track `AGENTS.md`, `CLAUDE.md` and `REVIEW.md`. Keep `CLAUDE.local.md`, `.claude/settings.local.json` and `.agent-handoff.md` local.

## Verification

Run the checks relevant to the change.

```sh
make format-check
make check-analysis
make check-dashboard DEFORMATION_DATA=examples/deformation ENERGY_FLOW_DATA=examples/scholtes-flow
git diff --check
```

Exclude generated files, virtual environments, caches, personal paths and secrets from Git. Commit and push only on explicit request.

## Readability and Japanese prose

Use English for the entry point and cross-link the Japanese edition. Compare the conditions, figures and limitations after each change. When editing a figure or table, identify the input data, editable script or configuration, and outputs to regenerate. State what to consult and what to edit. Flag any unverified update or conflict procedure. Preserve mathematical guarantees and output formats across C++ computations, Python analysis, the CLI and written results.

### Code review

- Check that types, variables and tests refer to the actual energy, gradient, equal-length constraint, separation distance and PH radius convention. Numerical monitoring does not prove preservation of topology.
- Before reporting a naming error or a redundant guard, inspect the types, callers, callees, specifications and tests. Locate the runtime checks that enforce invariants for degenerate configurations, nonfinite inputs, array shapes and files from outside the application.
- Report unknown reasons for thresholds, caps, retries and fallbacks without inventing explanations.
- Check names, comments, test descriptions and complex expressions against behavior. Review branches, variable lifetimes, responsibility boundaries and test setup as needed. Keep clear short expressions and guards.
- Avoid repeating formatter, lint and type diagnostics. During review keep code unchanged and identify the evidence and likely failure or misunderstanding. Put unknowns under `Areas not verified` and preferences under optional suggestions.

### Editing Japanese

Preserve claims, conditions, exceptions, negation, quantities, order, comparisons, certainty and tense. Keep permission, ability, obligation and guarantee distinct. Distinguish completed, current and planned behavior.

Avoid inventing actors, causes, owners, values or intentions. Explain inputs, operations, outputs and conditions concretely. Report unresolved questions outside the reader-facing text. Keep established terms, equations, identifiers, quotations, register, required headings, meaningful punctuation, reasoning, derivations, examples and constraints. Avoid mechanical substitutions and sentence-length targets.

Compare the revised text with the original, supporting material and diff. Check links and headings. Preserve local formatting and comment conventions and the scope of verified guarantees.

See the [readability article](https://qiita.com/ZHAOJIAYI/items/cac18ca08732455c0f7d) and [pinned yomiyasu 2.5.0 revision](https://github.com/nanaism/yomiyasu/blob/8394e099486aaa2e28cf89992e46f5ebe5ed839d/skills/yomiyasu/SKILL.md). Review upstream changes before adoption. Keep external scripts, permissions and full skill text out of this project.

### Stop hook

Codex and Claude Code register `scripts/agent_review_stop.py` in `.codex/hooks.json` and `.claude/settings.json`. On the first Stop event, review only this session's changes and proposed answer. Do not repeat when `stop_hook_active` is true. This is a reminder. It provides neither independent review nor automatic verification of meaning.

Do not launch upstream checks, bulk reads, automatic edits, conversation logging, another agent or external transmission for this step. Keep existing Git hooks and verification steps. Reopen the project and trust new or modified Codex hooks under `/hooks` or Settings > Hooks before expecting them to run. Reopen Claude Code and confirm registration under `/hooks`.

## Explaining decisions

Before substantial changes, record the purpose, exclusions, expected behavior, failures and acceptance criteria in the existing specification, issue or work record. Investigate available evidence and ask only about consequential unresolved choices, giving a recommendation and impact.

Lead from the [index](docs/README.md) to [architecture](docs/architecture.md), related mathematical notes, [output formats](docs/data-analysis.md), code and tests. Link to detailed procedures. Give each major decision a heading or ID, rationale, alternatives, conditions and supported consequences. Trace domains, assumptions, discretization, constraints, the boundary between C++ and Python, and the distinction between finite-precision observations and mathematical guarantees. Leave undocumented reasons unverified.

Identify files and checks in the plan. Compare actual changes with that plan, update explanations with the implementation and report limitations. Help the owner explain the design without assuming understanding. Keep small changes brief. Avoid imposing HTML, long plans, extra hierarchies or fixed review counts. Preserve independent review, permission, publication and commit requirements. Do not automatically add agents or external skills. See [the article on understanding AI-assisted development](https://zenn.dev/avaintelligence/articles/dont-outsource-understanding-to-ai).

## Browser and runtime

Prefer React and TypeScript with explicit API contracts for interactive pages. Evaluate the existing design, user actions, state, figures, tables, failures, checks and deployment before choosing a UI. Do not choose Streamlit by default or base this choice on ease of prototyping alone. Document APIs and necessary persistence without adding unneeded databases or cloud services.

Follow Modern Web Guidance and check types, API contracts, builds and real browser interactions and layout. Keep local UI and API specifications, startup and tests in the [dashboard guide](docs/web-dashboard.md). Preserve calculations, CSV and JSON formats, mathematical caveats and PH tracking. Do not add external hosting configuration.

## Data changes

When changing acquisition, transformation or storage, follow the [data engineering procedure](docs/data-engineering-practice.md). Check input versions, granularity, keys, reruns, partial failures, reads of completed results and recovery criteria against the contracts with synthetic inputs in temporary storage. Distinguish automated tests from operations on real data or external APIs. Preserve publication, cost and commit approvals.
