#!/bin/sh
# Fetch Eigen, verify the checksum and install inside the project.
# Pin header-only dependencies too so local builds and CI use the same numerical code.
set -eu
export LC_ALL=C

eigen_project_root=$(CDPATH= cd -P "$(dirname "$0")/.." && pwd)
eigen_version=3.4.0
eigen_url="https://gitlab.com/libeigen/eigen/-/archive/$eigen_version/eigen-$eigen_version.tar.gz"
eigen_sha=8586084f71f9bde545ee7fa6d00288b264a2b7ac3607b974e54d13e7162c1c72
eigen_cache="$eigen_project_root/.cache/native"
eigen_prefix="$eigen_project_root/.native-env/include/eigen3"
eigen_stamp="$eigen_project_root/.native-env/.stamps/eigen-$eigen_version"
eigen_archive="$eigen_cache/eigen-$eigen_version.tar.gz"

if [ -f "$eigen_stamp" ] &&
    [ "$(cat "$eigen_stamp")" = "$eigen_sha" ] &&
    [ -s "$eigen_prefix/Eigen/Core" ]; then
    printf 'Project Eigen %s is ready: %s\n' "$eigen_version" "$eigen_prefix"
    exit 0
fi

for eigen_tool in awk c++ curl tar mktemp cp; do
    if ! command -v "$eigen_tool" >/dev/null 2>&1; then
        printf 'Required command not found: %s\n' "$eigen_tool" >&2
        exit 1
    fi
done
if command -v sha256sum >/dev/null 2>&1; then
    eigen_sha_tool=sha256sum
elif command -v shasum >/dev/null 2>&1; then
    eigen_sha_tool=shasum
else
    printf '%s\n' 'Required command not found: sha256sum or shasum.' >&2
    exit 1
fi

eigen_hash() {
    if [ "$eigen_sha_tool" = sha256sum ]; then
        sha256sum "$1" | awk '{print $1}'
    else
        shasum -a 256 "$1" | awk '{print $1}'
    fi
}

mkdir -p "$eigen_cache" "$(dirname "$eigen_stamp")"
if [ ! -f "$eigen_archive" ]; then
    eigen_download=$(mktemp "$eigen_cache/eigen.download.XXXXXX")
    # Verify under a temporary name so a partial download cannot become a cached archive.
    curl --fail --location --retry 3 --connect-timeout 30 \
        --output "$eigen_download" "$eigen_url"
    if [ "$(eigen_hash "$eigen_download")" != "$eigen_sha" ]; then
        printf 'SHA256 mismatch; download retained at %s\n' "$eigen_download" >&2
        exit 1
    fi
    mv "$eigen_download" "$eigen_archive"
fi
if [ "$(eigen_hash "$eigen_archive")" != "$eigen_sha" ]; then
    printf 'SHA256 mismatch; cached archive left unchanged: %s\n' "$eigen_archive" >&2
    exit 1
fi
if [ -e "$eigen_prefix" ]; then
    printf 'Unmanaged or incomplete Eigen installation left unchanged: %s\n' "$eigen_prefix" >&2
    exit 1
fi

eigen_extract=$(mktemp -d "$eigen_cache/eigen-extract.XXXXXX")
tar -xzf "$eigen_archive" -C "$eigen_extract"
eigen_source="$eigen_extract/eigen-$eigen_version"
if [ ! -s "$eigen_source/Eigen/Core" ]; then
    printf 'Eigen headers were not found after extraction: %s\n' "$eigen_source" >&2
    exit 1
fi
eigen_stage=$(mktemp -d "$eigen_cache/eigen-stage.XXXXXX")
mkdir -p "$eigen_stage/eigen3"
cp -R "$eigen_source/Eigen" "$eigen_source/unsupported" "$eigen_stage/eigen3/"
cp "$eigen_source/COPYING.MPL2" "$eigen_stage/eigen3/"

# Compile with the actual include path to detect installation errors during setup.
eigen_probe=$(mktemp -d "$eigen_cache/eigen-probe.XXXXXX")
cat >"$eigen_probe/probe.cpp" <<'CPP'
#include <Eigen/Core>
int main() {
    const Eigen::Vector3d value(1.0, 2.0, 2.0);
    return value.norm() == 3.0 ? 0 : 1;
}
CPP
c++ -std=c++20 -I "$eigen_stage/eigen3" "$eigen_probe/probe.cpp" -o "$eigen_probe/probe"
"$eigen_probe/probe"
mkdir -p "$(dirname "$eigen_prefix")"
mv "$eigen_stage/eigen3" "$eigen_prefix"
printf '%s\n' "$eigen_sha" >"$eigen_stamp"
printf 'Project Eigen %s is ready: %s\n' "$eigen_version" "$eigen_prefix"
