#!/usr/bin/env python3
"""HTTP 契約、全画面の保存済みデータ、選択と読取境界を検証する"""

import json
import os
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import pandas as pd
from fastapi.testclient import TestClient

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "dashboard"))

from app import DATASETS, VIEWS, create_app  # noqa: E402
from data_access import data_file  # noqa: E402
from presentation import Page  # noqa: E402


def blocks_of(blocks, kind):
    """折り畳み領域を含めて同じ種類の表示要素を抽出する"""
    return [block for block in blocks if block["kind"] == kind] + [
        child for block in blocks for child in blocks_of(block["children"], kind)
    ]


def main():
    """ソケットなしで正常系と外部入力の失敗系を確認する"""
    # HTTP 応答へ直列化する段階でも、微小値と欠損を区別する
    small_values = [1.23456789123e-12, 1.23456789123e-14, 1.23456789123e-15, 0.0, None]
    page = Page("precision", {})
    page.table(pd.DataFrame({"persistence": small_values}))
    rows = json.loads(page.response().model_dump_json())["blocks"][0]["rows"]
    assert [row[0] for row in rows] == small_values
    with TestClient(create_app(), base_url="http://127.0.0.1") as client:
        catalog = client.get("/api/catalog").json()
        assert len(catalog["views"]) == len(VIEWS)
        for entry in catalog["views"]:
            endpoint = f"/api/views/{entry['id']}"
            response = client.get(endpoint)
            assert response.status_code == 200, (entry["id"], response.text)
            view = response.json()
            assert view["version"] == 1
            assert len(blocks_of(view["blocks"], "figure")) >= 2
            # 初期値だけでなく全結び目・端の選択肢と PH 軌跡を通す
            for control in view["controls"]:
                if control["kind"] != "select":
                    continue
                options = control["options"]
                chosen = options if "knot" in control["key"] else [options[0], options[-1]]
                for option in chosen:
                    selected = client.get(endpoint, params={control["key"]: option["value"]})
                    assert selected.status_code == 200, selected.text
                    selected_view = selected.json()
                    for track in selected_view["controls"]:
                        if track["key"].endswith("-track"):
                            tracked = client.get(
                                endpoint,
                                params={
                                    control["key"]: option["value"],
                                    track["key"]: track["options"][-1]["value"],
                                },
                            )
                            assert tracked.status_code == 200, tracked.text
                            assert blocks_of(tracked.json()["blocks"], "table")
            assert client.get(endpoint, params={"path": "../../outside"}).status_code == 422
            if view["controls"]:
                key = view["controls"][0]["key"]
                assert client.get(endpoint, params={key: "../../outside"}).status_code == 422
            if view["controls"]:
                first = view["controls"][0]
                assert (
                    client.get(endpoint, params=[(first["key"], first["value"])] * 2).status_code
                    == 422
                )
            for control in view["controls"]:
                if control["kind"] == "range":
                    for invalid in ["nan", "inf", str(control["maximum"] + 1)]:
                        assert (
                            client.get(endpoint, params={control["key"]: invalid}).status_code
                            == 422
                        )
            assert client.get(endpoint, params={"long": "x" * 4097}).status_code == 422
            assert response.headers["cache-control"] == "no-store"
            print(f"PASS {entry['id']}: charts, selections, tables, input validation")
        assert client.get("/api/views/not-a-view").status_code == 404
        assert client.get("/api/catalog", headers={"Host": "attacker.invalid"}).status_code == 400
        assert (
            client.get("/api/catalog", headers={"Origin": "https://attacker.invalid"}).status_code
            == 403
        )
        assert (
            client.get("/api/catalog", headers={"Sec-Fetch-Site": "cross-site"}).status_code == 403
        )
        assert client.post("/api/catalog").status_code == 405
        assert client.get("/openapi.json").status_code == 200
        assert client.get("/docs").status_code == 404
        assert client.get("/redoc").status_code == 404
    with TemporaryDirectory() as directory:
        root = Path(directory)
        outside = root / "outside.csv"
        outside.write_text("private")
        inside = root / "data"
        inside.mkdir()
        (inside / "escape.csv").symlink_to(outside)
        for parts in [("..", "outside.csv"), ("escape.csv",)]:
            try:
                data_file(inside, *parts)
            except ValueError:
                pass
            else:
                raise AssertionError("読取ルート外への参照を拒否できませんでした")
        missing = {env: str(inside) for env, _ in DATASETS.values()}
        with (
            patch.dict(os.environ, missing),
            TestClient(create_app(), base_url="http://127.0.0.1") as client,
        ):
            response = client.get(f"/api/views/{next(iter(VIEWS))}")
            assert response.status_code == 409
            assert directory not in response.text
            for malformed in ["null", "[]", '"not an object"', "1", "{invalid"]:
                (inside / "results.json").write_text(malformed)
                for view_id in VIEWS:
                    response = client.get(f"/api/views/{view_id}")
                    assert response.status_code == 409, (view_id, malformed, response.text)
                    assert directory not in response.text
    print("PASS missing data, same-origin, host validation, path and symlink boundaries")


if __name__ == "__main__":
    main()
