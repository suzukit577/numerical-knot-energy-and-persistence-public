"""Serve the read-only experiment API and local UI."""

import os
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware

from data_access import DeformationData
from deformation_views import render_knot_deformation, render_knot_energy_flow
from presentation import InvalidSelection, Page, ViewResponse

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATASETS = {
    "deformation": ("PHK_DEFORMATION_DIR", "examples/deformation"),
    "energy-flow": ("PHK_ENERGY_FLOW_DIR", "examples/scholtes-flow"),
}
VIEWS = {
    "deformation": (
        "Linear deformation and PH",
        "deformation",
        DeformationData,
        render_knot_deformation,
    ),
    "energy-flow": (
        "Energy descent and PH",
        "energy-flow",
        DeformationData,
        render_knot_energy_flow,
    ),
}


def create_app() -> FastAPI:
    """Fix the data roots at startup so a request cannot supply a path."""
    app = FastAPI(title="Knot persistence API", version="1.0.0", docs_url=None, redoc_url=None)
    roots = {
        key: Path(os.environ.get(env, PROJECT_ROOT / default)).expanduser().resolve()
        for key, (env, default) in DATASETS.items()
    }
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost", "[::1]"])

    @app.middleware("http")
    async def local_origin(request: Request, call_next):
        """Block browser requests from other sites."""
        origin = request.headers.get("origin")
        if request.headers.get("sec-fetch-site") == "cross-site" or (
            origin and origin != f"{request.url.scheme}://{request.url.netloc}"
        ):
            return JSONResponse({"detail": "Cross-origin access is not allowed."}, status_code=403)
        response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        return response

    @app.get("/api/catalog")
    def catalog():
        """List the available views without exposing absolute paths."""
        return {
            "views": [
                {
                    "id": key,
                    "title": title,
                    "available": (roots[dataset] / "results.json").is_file(),
                }
                for key, (title, dataset, _, _) in VIEWS.items()
            ]
        }

    @app.get("/api/views/{view_id}", response_model=ViewResponse)
    def view(view_id: str, request: Request):
        """Build the view using the same numerical conventions as the plots."""
        if view_id not in VIEWS:
            raise HTTPException(404, "View not found.")
        title, dataset, loader, render = VIEWS[view_id]
        if len(request.url.query) > 4096:
            raise HTTPException(422, "The selection is too long.")
        if len(request.query_params.multi_items()) != len(request.query_params):
            raise HTTPException(422, "A selection parameter occurs more than once.")
        page = Page(title, dict(request.query_params))
        try:
            render(loader.load(roots[dataset]), page)
            return page.response()
        except InvalidSelection as error:
            raise HTTPException(422, str(error)) from error
        except (OSError, ValueError, KeyError, IndexError, TypeError) as error:
            # Keep local paths and internal exceptions out of the response.
            raise HTTPException(
                409,
                "Cannot read saved data. Check the input directories and the steps used to generate the data.",
            ) from error

    dist = PROJECT_ROOT / "frontend/dist"
    if dist.is_dir():
        app.mount("/", StaticFiles(directory=dist, html=True), name="frontend")
    return app


app = create_app()
