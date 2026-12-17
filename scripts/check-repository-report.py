#!/usr/bin/env python3
"""追跡中の Markdown と SVG を一時生成結果と比較する

GIF と MP4 は encoder 依存のバイト差があるため対象外とする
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
    Path("docs/assets/energy-ph-comparison.svg"),
    Path("docs/assets/multistart-comparison.svg"),
)


def main() -> None:
    """一時ディレクトリで再生成し、古い追跡ファイルを拒否する"""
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
            # 最初の差分を表示し、再生成が必要な理由を CI から追えるようにする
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
    print("追跡中の Markdown と SVG は同梱データと一致している")


if __name__ == "__main__":
    main()
