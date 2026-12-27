#!/usr/bin/env python3
"""Replay a Scholtes multistart dataset to isolate the last iteration's rejections."""

import argparse
import csv
import json
import subprocess
import tempfile
from collections import deque
from pathlib import Path

from energy_flow_config import TERMINATION_REASONS
from run_knot_energy_flow import GENERATOR

COUNTERS = ("rejected_by_retraction", "rejected_by_guard", "rejected_by_energy")


def replay(points: Path, iterations: int, tolerance: float) -> list[dict[str, str]]:
    """Retain only the last two frames. All vertices share the step diagnostics."""
    # A single native invocation preserves the original descent state across frames.
    with tempfile.TemporaryFile(mode="w+", encoding="utf-8") as output:
        subprocess.run(
            [
                str(GENERATOR),
                "points",
                str(points),
                "--frames",
                str(iterations + 1),
                "--steps-per-frame",
                "1",
                "--energy",
                "scholtes",
                "--exponent",
                "2",
                "--method",
                "gradient-descent",
                "--gradient-tolerance",
                str(tolerance),
                "--relative-gradient-tolerance",
                "0",
            ],
            stdout=output,
            check=True,
        )
        output.seek(0)
        frames = (row for row in csv.DictReader(output) if row["vertex"] == "0")
        return list(deque(frames, maxlen=2))


def inspect_stops(root: Path) -> list[dict[str, object]]:
    """Reject mismatched endpoints before taking differences of cumulative counts."""
    metadata = json.loads((root / "results.json").read_text(encoding="utf-8"))
    flow = root / "energy-flow"
    settings = json.loads((flow / "results.json").read_text(encoding="utf-8"))
    if (
        metadata["energy_model"] != "scholtes"
        or settings["optimizer"] != "gradient-descent"
        or settings["relative_gradient_tolerance"] != 0
    ):
        raise ValueError("Expected the Scholtes multistart gradient descent settings.")
    budget = metadata["maximum_iterations"]
    if not 1 <= budget < 10000:
        raise ValueError(
            "One frame per iteration plus the initial frame must fit the 10,000-frame limit."
        )
    results = []
    for start in metadata["starts"]:
        label = start["label"]
        points = root / start["points_file"]
        summary = flow / label / "summary.csv"
        if not all(p.resolve().is_relative_to(root.resolve()) for p in (points, summary)):
            raise ValueError("Start and summary paths must stay inside the dataset.")
        with summary.open(encoding="utf-8") as saved:
            terminal = list(csv.DictReader(saved))[-1]
        rows = replay(points, budget, metadata["gradient_tolerance"])
        last = rows[-1]
        for field in (
            "iteration",
            "accepted_step",
            "termination_code",
            "energy",
            "gradient_norm",
            *COUNTERS,
        ):
            if float(last[field]) != float(terminal[field]):
                raise ValueError(f"{label}: replay differs from saved {field}")
        result = {
            "label": label,
            "iteration": int(last["iteration"]),
            "reason": TERMINATION_REASONS[int(last["termination_code"])],
        }
        for key in COUNTERS:
            result[key] = int(last[key]) - int(rows[-2][key]) if len(rows) == 2 else None
        results.append(result)
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", type=Path)
    print(json.dumps(inspect_stops(parser.parse_args().dataset), indent=2))
