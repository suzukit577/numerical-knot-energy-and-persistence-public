#!/bin/sh
# Keep native dependencies and Python caches in the project.
set -eu
project_root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
# Local caches keep analysis independent of the user's package and plotting state
# and avoid changing that state.
export UV_CACHE_DIR="$project_root/.cache/uv"
export UV_PYTHON_DOWNLOADS=never
export MPLCONFIGDIR="$project_root/.cache/matplotlib"
export XDG_CACHE_HOME="$project_root/.cache"
export HOMCLOUD_USE_BUILTIN_BOOST_CGAL=1
# Prefer project builds of GMP and MPFR without changing the system toolchain.
export CPLUS_INCLUDE_PATH="$project_root/.native-env/include${CPLUS_INCLUDE_PATH:+:$CPLUS_INCLUDE_PATH}"
export LIBRARY_PATH="$project_root/.native-env/lib${LIBRARY_PATH:+:$LIBRARY_PATH}"
mkdir -p "$MPLCONFIGDIR"
exec "$@"
