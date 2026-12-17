"""Record the C++ build environment and source tree state.

Collect provenance separately from simulation so runners can share the same
Git and platform queries.
"""

import json
import platform
import subprocess
from pathlib import Path


def _capture(command: list[str], cwd: Path) -> str:
    """Return command output without the trailing newline."""
    return subprocess.run(
        command,
        cwd=cwd,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()


def collect_native_provenance(project_root: Path, binaries: tuple[Path, ...]) -> dict:
    """Collect Git state, OS details and build information for each native binary."""
    binary_info = {}
    for binary in binaries:
        # Ask each CLI for its embedded values rather than guessing from the Python environment.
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
