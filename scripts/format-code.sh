#!/bin/sh
# 各formatterを一度適用した後、全hookを再実行して結果が安定したことを確認する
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

# formatter hookはファイル変更後に非0を返すため、最後の実行で想定内の書換えと
# 継続する整形・検証エラーを区別する
for format_hook in ruff ruff-format clang-format shfmt trailing-whitespace end-of-file-fixer; do
    "$format_pre_commit" run "$format_hook" --all-files || true
done
exec "$format_pre_commit" run --all-files
