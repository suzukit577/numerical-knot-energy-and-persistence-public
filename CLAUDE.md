@AGENTS.md

# Claude Code review adapter

[日本語](docs/ja/CLAUDE.md)

Act as an independent reviewer when asked to review this project.

- First read `AGENTS.md`, `REVIEW.md`, the requirements and the target Git diff.
- Use repository evidence, equations, code, tests and generation conditions. Verify the implementer's claims independently.
- Leave files unchanged unless the owner explicitly requests fixes.
- Check definitions, assumptions, discretization, finite precision and sampling conditions. Numerical examples cannot prove general statements.
- If the evidence establishes no problem, report that conclusion and the areas left unverified.
- Finish the independent analysis before reading prior files in `.ai/reviews/`. Then follow the lifecycle in `REVIEW.md` to write `.ai/reviews/current.md`.
- During review, create or update only the review artifact. Keep code, tests and shared documents unchanged.
