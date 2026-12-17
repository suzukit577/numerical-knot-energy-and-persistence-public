#!/usr/bin/env python3
"""Compare tracked Markdown and SVG files with a fresh build.

Exclude GIF and MP4 because encoders may emit different bytes.
"""

import difflib
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
GENERATED_FILES = (
    Path("README.md"),
    Path("docs/numerical-results.md"),
    Path("docs/ja/README.md"),
    Path("docs/ja/numerical-results.md"),
    Path("docs/assets/energy-ph-comparison.svg"),
    Path("docs/assets/multistart-comparison.svg"),
)


def main() -> None:
    """Regenerate in a temporary directory and reject stale tracked outputs."""
    with tempfile.TemporaryDirectory(prefix="knot-report-") as temporary:
        root = Path(temporary)
        generated_docs = root / "docs"
        generated_readme = root / "README.md"
        shutil.copy2(PROJECT_ROOT / "README.md", generated_readme)
        subprocess.run(
            [
                sys.executable,
                str(PROJECT_ROOT / "analysis/generate_repository_report.py"),
                "--output-docs",
                str(generated_docs),
                "--readme",
                str(generated_readme),
                "--skip-video",
            ],
            cwd=PROJECT_ROOT,
            check=True,
        )
        stale = []
        for relative in GENERATED_FILES:
            expected = PROJECT_ROOT / relative
            actual = root / relative
            if expected.read_bytes() == actual.read_bytes():
                continue
            stale.append(str(relative))
            # Show the first differences in CI so maintainers can see why a rebuild is needed.
            difference = difflib.unified_diff(
                expected.read_text(encoding="utf-8").splitlines(),
                actual.read_text(encoding="utf-8").splitlines(),
                fromfile=f"tracked/{relative}",
                tofile=f"generated/{relative}",
                lineterm="",
            )
            print("\n".join(list(difference)[:80]))
        if stale:
            raise SystemExit(f"stale repository report files: {', '.join(stale)}")
    print("Both reports, README summaries and SVG figures match the bundled data.")


if __name__ == "__main__":
    main()
