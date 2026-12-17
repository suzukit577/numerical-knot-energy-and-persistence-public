#!/usr/bin/env python3
"""ソースモジュールの行数を設計レビュー用の弱い signal として報告する"""

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOTS = ("analysis", "dashboard", "numerics", "scripts")
SOURCE_SUFFIXES = {".py", ".cpp", ".hpp", ".h", ".sh"}
REVIEW_LINES = 500
DECOMPOSITION_LINES = 700
STRONG_CANDIDATE_LINES = 1000


def source_files() -> list[Path]:
    """キャッシュと生成物を除き、保守対象のソースモジュールを返す"""
    files = []
    for root_name in SOURCE_ROOTS:
        root = PROJECT_ROOT / root_name
        files.extend(
            path
            for path in root.rglob("*")
            if path.is_file() and path.suffix in SOURCE_SUFFIXES and "__pycache__" not in path.parts
        )
    return sorted(files)


def main() -> int:
    """行数の段階を報告し、行数だけでは検査を失敗させない"""
    files = source_files()
    findings: list[tuple[Path, int, str]] = []
    for path in files:
        # splitlinesを使い、末尾改行の有無に依存せず論理行数を数える
        count = len(path.read_text(encoding="utf-8").splitlines())
        relative = path.relative_to(PROJECT_ROOT)
        if count > STRONG_CANDIDATE_LINES:
            findings.append((relative, count, "strong split candidate; document any exception"))
        elif count > DECOMPOSITION_LINES:
            findings.append(
                (relative, count, "compare natural boundaries with cross-file movement")
            )
        elif count > REVIEW_LINES:
            findings.append((relative, count, "review responsibility if complexity is increasing"))

    for path, count, guidance in findings:
        print(f"Module-size advisory: {path} has {count} lines; {guidance}.")
    print(f"Checked {len(files)} source modules; LOC advisories do not fail this check.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
