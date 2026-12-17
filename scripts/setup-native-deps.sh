#!/bin/sh
# Build GMP and MPFR locally for HomCloud without installing system packages.
# Requires make, C and C++ compilers, curl, tar and a SHA-256 utility.
# If m4 is missing, build GMP's portable C implementation.
# Locking, verified downloads, builds, installation and link tests form one operation.
# Keeping them together takes this script slightly beyond 200 lines.
set -eu
export LC_ALL=C

native_project_root=$(CDPATH= cd -P "$(dirname "$0")/.." && pwd)
native_prefix="$native_project_root/.native-env"
native_cache="$native_project_root/.cache/native"
native_build_root="$native_project_root/.build/native-deps"
native_platform="$(uname -s)-$(uname -m)"
native_revision=1
native_gmp_version=6.3.0
native_mpfr_version=4.2.2

# Use official release archives. The following references corroborate their hashes.
# GMP: https://git.openwrt.org/openwrt/openwrt/tree/?path=package%2Flibs%2Fgmp%2FMakefile
# MPFR: https://gcc.gnu.org/pipermail/gcc/2025-March/245769.html
native_gmp_url=https://ftp.gnu.org/gnu/gmp/gmp-6.3.0.tar.gz
native_gmp_sha=e56fd59d76810932a0555aa15a14b61c16bed66110d3c75cc2ac49ddaa9ab24c
native_mpfr_url=https://www.mpfr.org/mpfr-4.2.2/mpfr-4.2.2.tar.gz
native_mpfr_sha=826cbb24610bd193f36fde172233fb8c009f3f5c2ad99f644d0dea2e16a20e42

case "$native_platform" in
    Darwin-* | Linux-*) ;;
    *)
        printf '%s\n' 'Native dependency setup supports macOS and Linux.' >&2
        exit 1
        ;;
esac

native_jobs=${NATIVE_JOBS:-4}
case "$native_jobs" in
    '' | *[!0-9]* | 0)
        printf '%s\n' 'NATIVE_JOBS must be a positive integer.' >&2
        exit 1
        ;;
esac

native_assembly=--disable-assembly
# GMP assembly needs m4. Keep the portable path so minimal machines can run setup
# without implicitly installing system packages.
if command -v m4 >/dev/null 2>&1; then
    native_assembly=--enable-assembly
fi
native_build_id="$native_revision:$native_platform:$native_assembly"
native_stamp="$native_prefix/.stamps/gmp-$native_gmp_version-mpfr-$native_mpfr_version"

native_files_ready() {
    [ -s "$native_prefix/include/gmp.h" ] &&
        [ -s "$native_prefix/include/gmpxx.h" ] &&
        [ -s "$native_prefix/include/mpfr.h" ] &&
        [ -s "$native_prefix/lib/libgmp.a" ] &&
        [ -s "$native_prefix/lib/libgmpxx.a" ] &&
        [ -s "$native_prefix/lib/libmpfr.a" ]
}

if [ -f "$native_stamp" ] &&
    [ "$(cat "$native_stamp")" = "$native_build_id" ] && native_files_ready; then
    printf '%s\n' "Project GMP $native_gmp_version / MPFR $native_mpfr_version are ready: $native_prefix"
    exit 0
fi

for native_tool in make cc c++ curl tar awk mktemp; do
    if ! command -v "$native_tool" >/dev/null 2>&1; then
        printf 'Required command not found: %s\n' "$native_tool" >&2
        exit 1
    fi
done
if command -v sha256sum >/dev/null 2>&1; then
    native_sha_tool=sha256sum
elif command -v shasum >/dev/null 2>&1; then
    native_sha_tool=shasum
else
    printf '%s\n' 'Required command not found: sha256sum or shasum.' >&2
    exit 1
fi

mkdir -p "$native_cache/src" "$native_build_root" "$native_prefix/.stamps"
native_lock="$native_build_root/.setup-lock"
# Serialize builds with an atomic directory lock. Concurrent writes to a shared prefix
# could silently mix incompatible installations.
if ! mkdir "$native_lock" 2>/dev/null; then
    printf 'Native setup is already running, or a stale lock remains: %s\n' "$native_lock" >&2
    exit 1
fi
printf '%s\n' "$$" >"$native_lock/pid"
trap 'rm -f "$native_lock/pid"; rmdir "$native_lock"' 0
trap 'exit 129' HUP
trap 'exit 130' INT
trap 'exit 143' TERM
# Repeat the link test even when repairing a partial installation.
rm -f "$native_stamp"

native_log=
native_run() {
    if "$@" >>"$native_log" 2>&1; then
        return 0
    else
        native_status=$?
        printf 'Native setup failed (status %s). Log: %s\n' "$native_status" "$native_log" >&2
        tail -n 35 "$native_log" >&2
        exit "$native_status"
    fi
}

native_hash() {
    if [ "$native_sha_tool" = sha256sum ]; then
        sha256sum "$1" | awk '{print $1}'
    else
        shasum -a 256 "$1" | awk '{print $1}'
    fi
}

native_source() {
    native_archive="$native_cache/$1.tar.gz"
    if [ ! -f "$native_archive" ]; then
        # Download under a temporary name and cache only verified files so interrupted transfers
        # cannot be mistaken for complete archives.
        native_download=$(mktemp "$native_cache/$1.download.XXXXXX")
        printf 'Downloading %s\n' "$2"
        native_run curl --fail --location --retry 3 --connect-timeout 30 \
            --output "$native_download" "$2"
        if [ "$(native_hash "$native_download")" != "$3" ]; then
            printf 'SHA256 mismatch; download retained at %s\n' "$native_download" >&2
            exit 1
        fi
        mv "$native_download" "$native_archive"
    fi
    if [ "$(native_hash "$native_archive")" != "$3" ]; then
        printf 'SHA256 mismatch; cached archive left unchanged: %s\n' "$native_archive" >&2
        exit 1
    fi
    native_source_dir="$native_cache/src/$1"
    if [ ! -d "$native_source_dir" ]; then
        native_extract=$(mktemp -d "$native_cache/extract-$1.XXXXXX")
        native_run tar -xzf "$native_archive" -C "$native_extract"
        if [ ! -f "$native_extract/$1/configure" ]; then
            printf 'Missing configure in extracted archive: %s\n' "$native_extract" >&2
            exit 1
        fi
        printf '%s\n' "$3" >"$native_extract/$1/.archive-sha256"
        mv "$native_extract/$1" "$native_source_dir"
        rmdir "$native_extract"
    fi
    if [ ! -f "$native_source_dir/.archive-sha256" ] ||
        [ "$(cat "$native_source_dir/.archive-sha256")" != "$3" ]; then
        printf 'Unmanaged source directory left unchanged: %s\n' "$native_source_dir" >&2
        exit 1
    fi
}

native_build() {
    native_package="$1"
    native_version="$2"
    native_package_stamp="$native_prefix/.stamps/$native_package-$native_version"
    native_package_id="$native_build_id:$native_gmp_version"
    if [ -f "$native_package_stamp" ] &&
        [ "$(cat "$native_package_stamp")" = "$native_package_id" ] &&
        [ -s "$native_prefix/lib/lib$native_package.a" ] &&
        [ -s "$native_prefix/include/$native_package.h" ]; then
        if [ "$native_package" != gmp ] ||
            { [ -s "$native_prefix/lib/libgmpxx.a" ] && [ -s "$native_prefix/include/gmpxx.h" ]; }; then
            printf 'Using completed %s %s build.\n' "$native_package" "$native_version"
            return
        fi
    fi
    # Avoid overwriting libraries installed by a different process or method.
    native_owner="$native_prefix/.stamps/$native_package-owned"
    if [ ! -f "$native_owner" ]; then
        native_owned_paths="include/$native_package.h lib/lib$native_package.a lib/lib$native_package.la lib/pkgconfig/$native_package.pc"
        if [ "$native_package" = gmp ]; then
            native_owned_paths="$native_owned_paths include/gmpxx.h lib/libgmpxx.a lib/libgmpxx.la lib/pkgconfig/gmpxx.pc"
        fi
        for native_owned_path in $native_owned_paths; do
            if [ -e "$native_prefix/$native_owned_path" ] || [ -L "$native_prefix/$native_owned_path" ]; then
                printf 'Unmanaged %s installation left unchanged: %s\n' "$native_package" "$native_prefix/$native_owned_path" >&2
                exit 1
            fi
        done
    fi
    rm -f "$native_package_stamp"
    native_work=$(mktemp -d "$native_build_root/$native_package-$native_version.XXXXXX")
    native_log="$native_work/build.log"
    native_source "$native_package-$native_version" "$3" "$4"
    printf 'Building %s %s; log: %s\n' "$native_package" "$native_version" "$native_log"
    (
        cd "$native_work"
        if [ "$native_package" = gmp ]; then
            native_run sh "$native_source_dir/configure" --prefix="$native_prefix" \
                --libdir="$native_prefix/lib" --disable-shared --enable-static \
                --with-pic --enable-cxx "$native_assembly"
        else
            native_run sh "$native_source_dir/configure" --prefix="$native_prefix" \
                --libdir="$native_prefix/lib" --disable-shared --enable-static \
                --with-pic --with-gmp="$native_prefix"
        fi
        native_run make -j "$native_jobs"
        native_run make -j "$native_jobs" check
        printf '%s\n' "$native_package-$native_version" >"$native_owner"
        native_run make install
    )
    printf '%s\n' "$native_package_id" >"$native_package_stamp"
}

native_build gmp "$native_gmp_version" "$native_gmp_url" "$native_gmp_sha"
native_build mpfr "$native_mpfr_version" "$native_mpfr_url" "$native_mpfr_sha"

# Compile against the installed C++ headers and link explicitly to local static libraries.
native_probe=$(mktemp -d "$native_build_root/link-check.XXXXXX")
native_log="$native_probe/build.log"
cat >"$native_probe/probe.cpp" <<'CPP'
#include <gmpxx.h>
#include <mpfr.h>
#include <cstring>
#include <iostream>
int main() {
    mpq_class q(355, 113);
    mpfr_t x;
    mpfr_init2(x, 256);
    mpfr_set_q(x, q.get_mpq_t(), MPFR_RNDN);
    bool ok = mpfr_cmp_d(x, 3.14) > 0 && mpfr_cmp_d(x, 3.15) < 0
        && std::strcmp(gmp_version, "6.3.0") == 0
        && std::strcmp(mpfr_get_version(), "4.2.2") == 0;
    mpfr_clear(x);
    std::cout << "GMP " << gmp_version << ", MPFR " << mpfr_get_version() << '\n';
    return ok ? 0 : 1;
}
CPP
native_run c++ -I "$native_prefix/include" "$native_probe/probe.cpp" \
    "$native_prefix/lib/libmpfr.a" "$native_prefix/lib/libgmpxx.a" \
    "$native_prefix/lib/libgmp.a" -o "$native_probe/probe"
native_run "$native_probe/probe"
native_files_ready
printf '%s\n' "$native_build_id" >"$native_stamp"
printf 'Project GMP %s / MPFR %s are ready: %s\n' \
    "$native_gmp_version" "$native_mpfr_version" "$native_prefix"
