#!/usr/bin/env python3
"""Detect Markdown that can break mathematical expressions on GitHub."""

import re
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
MARKDOWN_ROOTS = (
    PROJECT_ROOT / "README.md",
    PROJECT_ROOT / "CONTRIBUTING.md",
    PROJECT_ROOT / "docs",
    PROJECT_ROOT / "examples",
)
FORBIDDEN_DELIMITERS = (r"\[", r"\]", r"\(", r"\)")
CJK = r"\u3040-\u30ff\u3400-\u9fff"
JAPANESE_PUNCTUATION = "、。，．"
INLINE_MATH = re.compile(r"(?<!\\)\$(.+?)(?<!\\)\$")
INLINE_CODE = re.compile(r"(?<!`)`([^`]+)`(?!`)")
FORBIDDEN_GITHUB_MACROS = (r"\operatorname",)


def markdown_files() -> list[Path]:
    """List public Markdown files in a stable order."""
    paths: list[Path] = []
    for root in MARKDOWN_ROOTS:
        if root.is_file():
            paths.append(root)
        elif root.is_dir():
            paths.extend(root.rglob("*.md"))
    return sorted(paths)


def mask_inline_code(line: str) -> str:
    """Exclude math notation inside inline code from prose checks."""
    return INLINE_CODE.sub(lambda match: " " * len(match.group(0)), line)


def check_tex_source(source: str, location: str) -> list[str]:
    """Detect unsupported TeX syntax in GitHub's math renderer."""
    violations: list[str] = []

    # Require TeX inequalities because Markdown can interpret raw angle brackets as HTML.
    if "<" in source or ">" in source:
        violations.append(f"{location}: use \\lt or \\gt instead of raw angle brackets in math")

    for macro in FORBIDDEN_GITHUB_MACROS:
        if macro in source:
            violations.append(f"{location}: GitHub math renderer does not allow {macro}")

    # Ignore escaped braces when counting TeX groups.
    opening = len(re.findall(r"(?<!\\)\{", source))
    closing = len(re.findall(r"(?<!\\)\}", source))
    if opening != closing:
        violations.append(f"{location}: unbalanced braces in math")
    return violations


def check_inline_math_boundaries(line: str, location: str) -> list[str]:
    """Check boundaries between Japanese text and inline math."""
    violations: list[str] = []
    masked = mask_inline_code(line)
    for match in INLINE_MATH.finditer(masked):
        violations.extend(check_tex_source(match.group(1), location))
        before_index = match.start() - 1
        after_index = match.end()
        before = masked[before_index] if before_index >= 0 else ""
        after = masked[after_index] if after_index < len(masked) else ""

        if re.match(f"[{CJK}]", before) or re.match(f"[{CJK}]", after):
            violations.append(f"{location}: add a half-width space around inline math")

        # Apply the repository's ASCII punctuation convention around inline formulas.
        near_before = before_index - 1 if before == " " else before_index
        near_after = after_index + 1 if after == " " else after_index
        if near_before >= 0 and masked[near_before] in JAPANESE_PUNCTUATION:
            violations.append(f"{location}: use an ASCII comma or period before inline math")
        if near_after < len(masked) and masked[near_after] in JAPANESE_PUNCTUATION:
            violations.append(f"{location}: use an ASCII comma or period after inline math")

        if before and before in ",.":
            violations.append(
                f"{location}: add a half-width space after punctuation before inline math"
            )
        if after in ",." and after_index + 1 < len(masked):
            following = masked[after_index + 1]
            if not following.isspace():
                violations.append(
                    f"{location}: add a half-width space after inline-math punctuation"
                )
    return violations


def check_display_math(lines: list[str], start: int, end: int, location: str) -> list[str]:
    """Require nonempty display math and check the surrounding fences."""
    violations: list[str] = []
    body = "\n".join(lines[start + 1 : end])
    if not body.strip():
        violations.append(f"{location}: display-math block is empty")

    violations.extend(check_tex_source(body, location))

    if start > 0 and lines[start - 1].strip():
        violations.append(f"{location}: add a blank line before display math")
    if end + 1 < len(lines) and lines[end + 1].strip():
        violations.append(f"{location}: add a blank line after display math")
    return violations


def main() -> int:
    """Report delimiter and spacing errors by location and fail only for violations."""
    violations: list[str] = []
    for path in markdown_files():
        lines = path.read_text(encoding="utf-8").splitlines()
        in_fence = False
        fence_start = 0
        fence_language = ""
        relative = path.relative_to(PROJECT_ROOT)
        for line_number, line in enumerate(lines, 1):
            stripped = line.strip()
            if not in_fence and stripped.startswith("```"):
                in_fence = True
                fence_start = line_number - 1
                fence_language = stripped[3:].strip()
                continue
            if in_fence and stripped == "```":
                if fence_language == "math":
                    location = f"{relative}:{fence_start + 1}"
                    violations.extend(
                        check_display_math(lines, fence_start, line_number - 1, location)
                    )
                in_fence = False
                fence_language = ""
                continue
            if in_fence:
                continue
            for delimiter in FORBIDDEN_DELIMITERS:
                if delimiter in line:
                    violations.append(f"{relative}:{line_number}: forbidden delimiter {delimiter}")
            location = f"{relative}:{line_number}"
            violations.extend(check_inline_math_boundaries(line, location))

            # Check code boundaries for readability after excluding examples from math parsing.
            for match in INLINE_CODE.finditer(line):
                before = line[match.start() - 1] if match.start() else ""
                after = line[match.end()] if match.end() < len(line) else ""
                if re.match(f"[{CJK}]", before) or re.match(f"[{CJK}]", after):
                    violations.append(f"{location}: add a half-width space around inline code")
        if in_fence:
            violations.append(f"{relative}:{fence_start + 1}: unclosed code fence")

    if violations:
        print("\n".join(violations))
        print("Use $...$ for inline math or a fenced math block for display math.")
        return 1

    print(f"Checked {len(markdown_files())} Markdown files for GitHub math delimiters and blocks.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
