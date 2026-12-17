"""Define the JSON view contract and validate selections independently of HTTP and rendering."""

import json
import math
from contextlib import contextmanager
from typing import Any, Literal

import pandas as pd
from pydantic import BaseModel, ConfigDict, Field


class Control(BaseModel):
    """Expose the choices allowed by the server and the current value."""

    key: str
    label: str
    kind: Literal["select", "range"]
    value: str
    options: list[dict[str, str]] = Field(default_factory=list)
    minimum: float | None = None
    maximum: float | None = None
    step: float | None = None


class Block(BaseModel):
    """Send plots, tables and prose as structured JSON."""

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
    """Publish the shared view contract in OpenAPI."""

    version: Literal[1] = 1
    title: str
    controls: list[Control]
    blocks: list[Block]


class InvalidSelection(ValueError):
    """Signal a selection that violates the view contract."""


class Page:
    """Validate selections and assemble one view."""

    def __init__(self, title: str, selection: dict[str, str]):
        self.title = title
        self.selection = selection
        self.controls: list[Control] = []
        self.blocks: list[Block] = []

    def select(self, label, options, *, key=None, index=0, value=None, format_func=str):
        """Pass only listed options to the data reader."""
        options = list(options)
        if not options:
            raise ValueError("No options are available.")
        key = key or label
        default = value if value in options else options[index]
        requested = self.selection.get(key, str(default))
        matching = [option for option in options if str(option) == requested]
        if not matching:
            raise InvalidSelection(f"Invalid selection for {label}.")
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
        """Pass only finite values within the allowed range to plot filters."""
        key = key or label
        try:
            selected = float(self.selection.get(key, value))
        except ValueError as error:
            raise InvalidSelection(f"Enter a number for {label}.") from error
        if not math.isfinite(selected) or not minimum <= selected <= maximum:
            raise InvalidSelection(f"Value out of range for {label}.")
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
        """Add a heading within the view."""
        self.blocks.append(Block(kind="heading", text=text.lstrip("# ")))

    def text(self, text):
        """Describe the evidence and its limitations."""
        self.blocks.append(Block(kind="text", text=str(text)))

    def notice(self, text, tone="info"):
        """Explain conditions and warnings in text so they do not depend on color."""
        self.blocks.append(Block(kind="notice", text=text, tone=tone))

    def metric(self, label, value, *, delta=None):
        """Keep the displayed precision and the change from the baseline."""
        self.blocks.append(Block(kind="metric", text=label, value=str(value), delta=delta))

    def figure(self, figure):
        """Serialize a Plotly figure and all its frames."""
        self.blocks.append(Block(kind="figure", figure=json.loads(figure.to_json())))

    def table(self, frame: pd.DataFrame):
        """Send plain values and encode missing entries as null."""
        # Fixed decimal places would lose significant digits for short-lived features.
        rows = frame.astype(object).where(pd.notna(frame), None).to_numpy().tolist()
        self.blocks.append(Block(kind="table", columns=list(map(str, frame.columns)), rows=rows))

    @contextmanager
    def details(self, title):
        """Group supplementary tables in a collapsible section."""
        parent = self.blocks
        self.blocks = []
        try:
            yield
        finally:
            children = self.blocks
            self.blocks = parent
            self.blocks.append(Block(kind="details", text=title, children=children))

    def response(self):
        """Reject any unrecognized parameters before returning the view."""
        allowed = {control.key for control in self.controls}
        if set(self.selection) - allowed:
            raise InvalidSelection("Unknown parameter for this view.")
        return ViewResponse(title=self.title, controls=self.controls, blocks=self.blocks)
