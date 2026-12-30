# Code review policy

[日本語](docs/ja/REVIEW.md)

## Purpose and inputs

Compare the requirements with repository evidence as an independent reviewer. Report issues in the mathematics, numerical procedures, code, documentation and publication boundaries. Leave project files unchanged during review.

Read the requirements and acceptance criteria, base and head revisions or target diff, relevant mathematical and design notes, checks already run and areas that remain unverified.

## Review dimensions

Check these in order of priority.

1. **Requirements.** Does the change meet the requested behavior and scope of guarantees?
2. **Mathematics.** Check domains, assumptions, notation, constraints, derivations and the distinction between cited results and original derivations.
3. **Numerical validity.** Compare claims with discretization error, finite precision, convergence and stability, random seeds, sampling conditions and tolerances.
4. **Topology and geometry.** Check closure, equal edge lengths, self-intersections, distances between nonadjacent edges and the objects and conventions used for PH.
5. **Implementation.** Inspect the C++ and Python boundary, array lengths, indices, exception handling, file I/O and behavior on failure.
6. **Reproducibility.** Trace dependency versions, commands, parameters, inputs, outputs and generation conditions.
7. **Tests.** Check normal and degenerate configurations, boundary values, invalid inputs and regressions.
8. **Documentation.** Compare the README, mathematical notes, data contracts, implementation and examples.
9. **Scope.** Identify unrelated refactoring, formatting, renaming or generated files.
10. **Security and publication.** Check for secrets, personal paths and third-party material, data or generated files whose redistribution terms remain unclear.

## Publication readiness

Apply this section when publishing, preparing a release or adding external data, images, documents or code.

- Inventory individual assets, including code, data, images, PDFs, quotations and generated files.
- Verify the author or provider, source URL, version, method of acquisition or generation, license, attribution and redistribution terms.
- Check the current tree, Git history, tags, releases and Git LFS for material that cannot be published.
- Confirm that `examples/` contains original reproducible computations with documented conditions and limitations.
- Inspect `AGENTS.md`, `CLAUDE.md`, `REVIEW.md` and shared configuration for credentials, personal paths, private endpoints and excessive permissions.
- Mark any asset with unresolved terms as `Blocked／unknown`. Do not assume permission.

## Findings

Report ID, severity (`BLOCKER`, `MAJOR` or `MINOR`), file and line, category, problem, failure scenario, evidence, proposed direction and confidence. Summarize the overall assessment, requirements and tests checked, unverified areas and remaining uncertainty. Prioritize effects on results, maintainability, reproducibility and publication eligibility over preferences.

## Review artifact

Claude Code saves each completed review to `.ai/reviews/current.md` even when it finds no defects. Complete the independent analysis using repository evidence, requirements, the Git diff and test results before reading prior artifacts.

Move any previous report to `.ai/reviews/archive/<YYYY-MM-DD-HHMM>.md` without relying on its contents. Record the review time, base and head or diff, requirements, documents and tests checked, summary, findings, gaps and residual uncertainty. Mark each finding `Codex validation: UNREVIEWED`.

Keep these temporary files local and untracked. Exclude credentials, personal absolute paths, private data and unnecessary source listings. Codex appends `VALID`, `PARTIALLY_VALID` or `INVALID`, evidence, response, verification and resolution commit. Record lasting decisions in architecture documents, decision records, specifications or tests.

## Verification

```sh
make format-check
make check-analysis
make check-dashboard DEFORMATION_DATA=examples/deformation ENERGY_FLOW_DATA=examples/scholtes-flow
git diff --check
```

Codex checks each finding against requirements and repository evidence, classifies it and makes the smallest change that addresses the verified part.

## Readability and accuracy

Follow [the editing guidelines](AGENTS.md#readability-and-japanese-prose) within existing scope and severity criteria. Explain how misleading names, comments or test descriptions can cause errors using the call path and specification. Separate uncertainties and style suggestions from findings.

Compare claims, conditions, negation, quantities, certainty, permissions, obligations, guarantees and tense with the original. Keep correctness, safety and numerical checks.

## Evidence for design decisions

Follow [the explanation guidelines](AGENTS.md#explaining-decisions). Trace the summary to reasons and evidence. Check domains, assumptions, discretization, constraints, the C++ and Python boundary and the distinction between numerical observations and mathematical guarantees against specifications, code and tests. Identify deviations from the plan, unsupported statements and untested work marked complete. Verify the evidence independently of the explanation. Document length, missing diagrams or HTML and unanswered questions about understanding alone do not establish a defect.

## Data processing

Check [the data engineering procedure](docs/data-engineering-practice.md) against actual storage, readers and synthetic tests for repeat runs, failures and recovery. Assess preservation, recovery and continuous availability separately. Leave untested operations and unconfirmed understanding explicit.
