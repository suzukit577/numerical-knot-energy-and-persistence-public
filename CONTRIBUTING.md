# Contributing

[日本語](docs/ja/contributing.md) · [Documentation](docs/README.md)

For setup instructions, see [Getting started](docs/getting-started.md). Before changing a numerical model, check the definitions of [Scholtes’ discrete Möbius energy](docs/scholtes-mobius-energy.md) and the [Fukuhara-type energy](docs/fukuhara-type-energy.md).

## Scope of a change

- Give each change a clear purpose. Keep unrelated formatting and refactoring separate.
- Distinguish published models, implementation conventions and numerical observations. A numerical example does not establish a theorem.
- Keep generated data, virtual environments, caches and build artifacts out of Git.
- Bind the dashboard only to `127.0.0.1`. Keep external hosting configuration out of this project.

## Code

- Use C++20 for the numerical geometry and optimization algorithms, and Python for PH calculations, aggregation and visualization.
- Keep responsibilities that change independently in separate modules, including data loading, numerical geometry, algorithms, visualization and orchestration.
- Follow [AGENTS.md](AGENTS.md) for module boundaries and file length. A long file is a reason to check complexity. Consider splitting it only if the parts differ in why they change, which way dependencies run, what state they own or how they are tested.
- Use classes to keep related state and invariants together. A simple one-off operation can remain a function.
- Name types for properties the implementation guarantees. Avoid introducing an abstract base class for a hypothetical second implementation.
- Limit CLI code to argument parsing and serialization. Keep formulas and domain logic in testable modules. When several runners implement the same state transitions, put the shared lifecycle in one place.
- Reconsider `KEEP`, `MERGE` and `SPLIT` before and after changing module boundaries. Update `docs/architecture.md` and `docs/module-guide.md` in the same change.
- Write docstrings and inline comments in English. Explain mathematical conventions, units, invariants, design choices, safety assumptions and interfaces with external tools. Avoid repeating the code in prose.
- At the start of each module, explain what it handles and what it leaves to neighboring modules.

## Documentation

- Use `README.md` for the project overview and `docs/README.md` for the documentation index. Keep the matching [Japanese overview](docs/ja/README.md) and [Japanese index](docs/ja/index.md) under `docs/ja/`. Update both languages together and link each page to its counterpart.
- Keep the literature review in `docs/technical-survey.md`, setup in `docs/getting-started.md`, model definitions and limitations in the energy pages, manifold theory in `docs/manifold-optimization.md`, data formats in `docs/data-analysis.md` and design decisions in `docs/architecture.md`.
- When adding, renaming or deleting a page, update the indexes and incoming links in the same change. Link to detailed explanations instead of duplicating them.
- Use `$...$` for inline math and fenced `math` blocks surrounded by blank lines for display math. Use only delimiters documented in [GitHub’s guide to mathematical expressions](https://docs.github.com/en/get-started/writing-on-github/working-with-advanced-formatting/writing-mathematical-expressions).
- In Japanese, separate Latin abbreviations, numbers, inline code and inline math from surrounding text with a space. Exceptions include parentheses and natural compounds in headings. See the [Japanese guide](docs/ja/contributing.md) for examples.
- In Japanese prose, use ASCII commas and periods next to inline math and follow them with a space.
- Use LaTeX for mathematical notation even in prose, for example `$\mathbb{R}^3$`. Define abbreviations on first use in each document.

## Checks

Run the checks relevant to your change.

```sh
make format-check   # Formatting, syntax and module length
make check-analysis # C++ build and PH smoke tests
make check-dashboard DEFORMATION_DATA=... ENERGY_FLOW_DATA=...
```

Run `make hooks-setup` once to enable the same formatting checks before each commit.
