"""保存済み実験の読み取り API とローカル UI 配信を所有する"""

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
    "deformation": ("可逆変形と PH", "deformation", DeformationData, render_knot_deformation),
    "energy-flow": ("エネルギー変形と PH", "energy-flow", DeformationData, render_knot_energy_flow),
}


def create_app() -> FastAPI:
    """起動時に入力ルートを固定し、リクエストから任意パスを受け取らない"""
    app = FastAPI(title="結び目 PH 可視化 API", version="1.0.0", docs_url=None, redoc_url=None)
    roots = {
        key: Path(os.environ.get(env, PROJECT_ROOT / default)).expanduser().resolve()
        for key, (env, default) in DATASETS.items()
    }
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost", "[::1]"])

    @app.middleware("http")
    async def local_origin(request: Request, call_next):
        """他サイトのブラウザーからローカル結果へアクセスさせない"""
        origin = request.headers.get("origin")
        if request.headers.get("sec-fetch-site") == "cross-site" or (
            origin and origin != f"{request.url.scheme}://{request.url.netloc}"
        ):
            return JSONResponse(
                {"detail": "別の origin からのアクセスは許可していません"}, status_code=403
            )
        response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        return response

    @app.get("/api/catalog")
    def catalog():
        """絶対パスを含めず、利用可能な画面を列挙する"""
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
        """既存図の数値規約を保持した表示モデルを返す"""
        if view_id not in VIEWS:
            raise HTTPException(404, "画面が見つかりません")
        title, dataset, loader, render = VIEWS[view_id]
        if len(request.url.query) > 4096:
            raise HTTPException(422, "選択条件が長すぎます")
        if len(request.query_params.multi_items()) != len(request.query_params):
            raise HTTPException(422, "選択条件が重複しています")
        page = Page(title, dict(request.query_params))
        try:
            render(loader.load(roots[dataset]), page)
            return page.response()
        except InvalidSelection as error:
            raise HTTPException(422, str(error)) from error
        except (OSError, ValueError, KeyError, IndexError, TypeError) as error:
            # ファイルパスや内部例外をレスポンスへ含めない
            raise HTTPException(
                409, "保存済みデータを読めません。起動時のデータ指定と生成手順を確認してください。"
            ) from error

    dist = PROJECT_ROOT / "frontend/dist"
    if dist.is_dir():
        app.mount("/", StaticFiles(directory=dist, html=True), name="frontend")
    return app


app = create_app()
