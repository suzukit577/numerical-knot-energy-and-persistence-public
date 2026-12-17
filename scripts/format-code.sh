#!/bin/sh
# Run each formatter once and rerun all hooks to check that the result is stable.
set -u

format_project_root=$(CDPATH= cd -P "$(dirname "$0")/.." && pwd)
format_pre_commit="$format_project_root/.venv/bin/pre-commit"
if [ ! -x "$format_pre_commit" ]; then
    printf '%s\n' 'Project pre-commit is missing. Run: make quality-setup' >&2
    exit 1
fi

export PRE_COMMIT_HOME="$format_project_root/.cache/pre-commit"
export UV_CACHE_DIR="$format_project_root/.cache/uv"
cd "$format_project_root"

# Formatters return nonzero after changing files. The final pass distinguishes
# expected edits from persistent formatting or validation failures.
for format_hook in ruff ruff-format clang-format shfmt trailing-whitespace end-of-file-fixer; do
    "$format_pre_commit" run "$format_hook" --all-files || true
done
exec "$format_pre_commit" run --all-files
