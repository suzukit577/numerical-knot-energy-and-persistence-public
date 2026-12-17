"""表示用 JSON 契約と選択値の検証を所有し、HTTP と描画から独立させる"""

import json
import math
from contextlib import contextmanager
from typing import Any, Literal

import pandas as pd
from pydantic import BaseModel, ConfigDict, Field


class Control(BaseModel):
    """サーバーが許可する選択肢と現在値を公開する"""

    key: str
    label: str
    kind: Literal["select", "range"]
    value: str
    options: list[dict[str, str]] = Field(default_factory=list)
    minimum: float | None = None
    maximum: float | None = None
    step: float | None = None


class Block(BaseModel):
    """図、数表、説明を HTML ではなく JSON として渡す"""

    model_config = ConfigDict(extra="forbid")
    kind: Literal["heading", "text", "notice", "metric", "figure", "table", "details"]
    text: str = ""
    tone: Literal["info", "success", "warning"] = "info"
    value: str = ""
    delta: str | None = None
    figure: dict[str, Any] | None = None
    columns: list[str] = Field(default_factory=list)
    rows: list[list[Any]] = Field(default_factory=list)
    children: list["Block"] = Field(default_factory=list)


class ViewResponse(BaseModel):
    """画面と API の共通契約を OpenAPI へ公開する"""

    version: Literal[1] = 1
    title: str
    controls: list[Control]
    blocks: list[Block]


class InvalidSelection(ValueError):
    """利用者が指定した選択値の契約違反を表す"""


class Page:
    """選択を検証し、一画面分の表示モデルを組み立てる"""

    def __init__(self, title: str, selection: dict[str, str]):
        self.title = title
        self.selection = selection
        self.controls: list[Control] = []
        self.blocks: list[Block] = []

    def select(self, label, options, *, key=None, index=0, value=None, format_func=str):
        """表示候補に含まれる値だけをデータ読込へ渡す"""
        options = list(options)
        if not options:
            raise ValueError("表示できる選択肢がありません")
        key = key or label
        default = value if value in options else options[index]
        requested = self.selection.get(key, str(default))
        matching = [option for option in options if str(option) == requested]
        if not matching:
            raise InvalidSelection(f"{label}の選択値が範囲外です")
        self.controls.append(
            Control(
                key=key,
                label=label,
                kind="select",
                value=requested,
                options=[
                    {"value": str(option), "label": str(format_func(option))} for option in options
                ],
            )
        )
        return matching[0]

    def range(self, label, minimum, maximum, value, *, step, key=None):
        """有限な範囲内の数値だけを図のフィルターへ渡す"""
        key = key or label
        try:
            selected = float(self.selection.get(key, value))
        except ValueError as error:
            raise InvalidSelection(f"{label}は数値で指定してください") from error
        if not math.isfinite(selected) or not minimum <= selected <= maximum:
            raise InvalidSelection(f"{label}が範囲外です")
        self.controls.append(
            Control(
                key=key,
                label=label,
                kind="range",
                value=str(selected),
                minimum=minimum,
                maximum=maximum,
                step=step,
            )
        )
        return selected

    def heading(self, text):
        """画面内の見出しを追加する"""
        self.blocks.append(Block(kind="heading", text=text.lstrip("# ")))

    def text(self, text):
        """根拠と限界の説明を保持する"""
        self.blocks.append(Block(kind="text", text=str(text)))

    def notice(self, text, tone="info"):
        """条件と警告を色に依存しない文章として渡す"""
        self.blocks.append(Block(kind="notice", text=text, tone=tone))

    def metric(self, label, value, *, delta=None):
        """表示済みの精度と差分をそのまま保持する"""
        self.blocks.append(Block(kind="metric", text=label, value=str(value), delta=delta))

    def figure(self, figure):
        """既存の Plotly 図と全フレームを JSON 化する"""
        self.blocks.append(Block(kind="figure", figure=json.loads(figure.to_json())))

    def table(self, frame: pd.DataFrame):
        """HTML を含めず、欠損を null とした数表を渡す"""
        # 小数固定桁で JSON 化すると短寿命点の有効桁を失うため、数値をそのまま渡す
        rows = frame.astype(object).where(pd.notna(frame), None).to_numpy().tolist()
        self.blocks.append(Block(kind="table", columns=list(map(str, frame.columns)), rows=rows))

    @contextmanager
    def details(self, title):
        """補足表を折り畳み領域へまとめる"""
        parent = self.blocks
        self.blocks = []
        try:
            yield
        finally:
            children = self.blocks
            self.blocks = parent
            self.blocks.append(Block(kind="details", text=title, children=children))

    def response(self):
        """未知のパラメーターを拒否して表示契約を確定する"""
        allowed = {control.key for control in self.controls}
        if set(self.selection) - allowed:
            raise InvalidSelection("この画面には存在しない選択項目です")
        return ViewResponse(title=self.title, controls=self.controls, blocks=self.blocks)
