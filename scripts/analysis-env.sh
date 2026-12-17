#!/bin/sh
# ネイティブ依存とPythonキャッシュをこのプロジェクト内に置く
set -eu
project_root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
# ローカルキャッシュを使い、解析実行がユーザー全体のパッケージ状態や描画状態に
# 依存したり、それらを変更したりしないようにする
export UV_CACHE_DIR="$project_root/.cache/uv"
export UV_PYTHON_DOWNLOADS=never
export MPLCONFIGDIR="$project_root/.cache/matplotlib"
export XDG_CACHE_HOME="$project_root/.cache"
export HOMCLOUD_USE_BUILTIN_BOOST_CGAL=1
# システムのツールチェーンを変更せず、プロジェクト内で構築したGMP/MPFRを優先する
export CPLUS_INCLUDE_PATH="$project_root/.native-env/include${CPLUS_INCLUDE_PATH:+:$CPLUS_INCLUDE_PATH}"
export LIBRARY_PATH="$project_root/.native-env/lib${LIBRARY_PATH:+:$LIBRARY_PATH}"
mkdir -p "$MPLCONFIGDIR"
exec "$@"
