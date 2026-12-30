# Local dashboard

[日本語](ja/web-dashboard.md) · [Documentation](README.md)

## What the viewer shows

Browse saved shapes alongside the corresponding persistence diagrams, histories, tables, assumptions and limitations.
React and TypeScript render the interface. FastAPI and Python load data and build figures using the existing Plotly functions.
The viewer never reruns the solver or HomCloud, changes CSV or JSON files, or uploads data.

The dashboard opens in English. Choose **日本語** or **English** to switch languages without losing the selected view, filters or frame. The browser remembers this choice when local storage is available. The interface translates captions and plot labels locally. Measurements, identifiers and filenames stay as recorded. Edit the label pairs in `frontend/src/messages.ja.json` and the rules for labels with computed values in `frontend/src/language.ts`.

## Startup and data directories

Install Node.js 22.12 or later and npm.
`make dashboard` installs locked Python dependencies, runs `npm ci --ignore-scripts`, checks types and builds the interface. Both UI and API use `http://127.0.0.1:8501`.
Set `DASHBOARD_PORT` for the port and `DEFORMATION_DATA` and `ENERGY_FLOW_DATA` for input directories.
The default directories contain the bundled results in `examples/`.
Change the startup settings and restart to switch directories.
The former path field has been removed so the browser cannot expand the read scope.
Missing or damaged files affect only their view. You can still switch to another experiment.

## API and display

| Endpoint | Input | Response |
| --- | --- | --- |
| `GET /api/catalog` | None | View IDs, names and data availability |
| `GET /api/views/{view_id}` | Keys and choices listed by the view | Version 1, title, controls, descriptions, metrics, Plotly figures and tables |
| `GET /openapi.json` | None | Schemas for `ViewResponse`, `Control` and `Block` |

The API returns 404 for an unknown view, 422 for unknown or duplicate keys and invalid or out-of-range choices, and 409 for missing or damaged data.
Error responses omit absolute paths and internal exception details.
The original figure functions preserve frame order, radius coordinates, measurement precision and the qualifications on numerical claims.
The viewer renders descriptions and table values as text.
Small nonzero PH values remain distinct from zero and missing values.
Playback starts only on request. A native range control supports keyboard navigation through stored frames.

## Responsibilities and dependencies

`frontend/src/main.tsx` starts the app. `App.tsx` handles navigation, filters, asynchronous requests and HTML. `Chart.tsx` creates and disposes of Plotly graphs and controls frame changes.
`frontend/src/types.ts` defines the view contract and formats numbers.
`dashboard/app.py` registers data roots at startup, handles requests, maps errors and serves static files.
`presentation.py` shares view models and selection validation. The `*_view*.py` modules compose experiment-specific explanations and plots.
The presentation API calls `data_access.py` and the plot functions. The numerical code has no dependency on HTTP or React.

The UI migration retained the solver, file formats and plot generation (`KEEP / NO_CHANGE`) and separated the old viewer into API and UI (`SPLIT / RESTRUCTURE_NOW`).
Saved files remain authoritative, so the viewer needs no database.

## Local access

Listen only on `127.0.0.1` and validate Host, browser Origin and Fetch Metadata.
CORS is disabled. Data roots are fixed at startup. The default `/docs` and `/redoc` pages load external scripts and are disabled. OpenAPI JSON remains available. Even after resolving symlinks in labels and files, reads must stay within a registered root.
Responses are not cached. The viewer has no feature to transmit measurements externally.
The server cannot identify or authenticate people sharing a computer. Use it only on a trusted local machine.

## Verification

`make check-dashboard` checks types, frontend tests and builds, all API views, options and tracking tables, invalid input, Host and Origin checks, path traversal and symlink rejection.
API tests use saved data without opening a listening socket.
After UI changes, test navigation, filter updates, frame selection, play and pause, tables, narrow screens and keyboard controls in a browser.
Switch views while a graph is resizing. A detached or hidden plot should receive no resize request. Check that visible plots still resize.
When dependencies change, run `npm --prefix frontend audit` and the existing Python security checks.
Keep generated `frontend/dist/` and `frontend/node_modules/` out of Git.
