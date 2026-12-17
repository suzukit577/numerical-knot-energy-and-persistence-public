"""C++ 実行ファイルとソースツリーの再現条件を収集する

数値結果の生成と provenance の記録を分け、各実験実行器で
Git や platform の呼び出しを重複させない
"""

import json
import platform
import subprocess
from pathlib import Path


def _capture(command: list[str], cwd: Path) -> str:
    """外部コマンドの標準出力を、末尾改行を除いて返す"""
    return subprocess.run(
        command,
        cwd=cwd,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()


def collect_native_provenance(project_root: Path, binaries: tuple[Path, ...]) -> dict:
    """Git、OS、各 C++ 実行ファイルのビルド情報を返す"""
    binary_info = {}
    for binary in binaries:
        # CLI 自身が埋め込み値を返すため、Python 実行環境から推定しない
        binary_info[binary.name] = json.loads(_capture([str(binary), "--build-info"], project_root))
    revision = _capture(["git", "rev-parse", "HEAD"], project_root)
    tracked_status = _capture(
        ["git", "status", "--porcelain", "--untracked-files=normal"], project_root
    )
    return {
        "git_commit": revision,
        "git_dirty": bool(tracked_status),
        "platform": platform.platform(),
        "machine": platform.machine(),
        "python_version": platform.python_version(),
        "binaries": binary_info,
    }
