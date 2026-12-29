#!/bin/sh
set -eu
HERE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
build=$(mktemp -d)
trap 'rm -f "$build/intersect.dylib"; rmdir "$build"' EXIT
export SWING_LIBRARY="$build/intersect.dylib"
if [ "$(uname)" = Darwin ]; then
    xcrun --sdk macosx clang++ -std=c++17 -O3 -fPIC -dynamiclib "$HERE/intersect.cpp" -o "$SWING_LIBRARY"
else
    "${CXX:-c++}" -std=c++17 -O3 -fPIC -shared "$HERE/intersect.cpp" -o "$SWING_LIBRARY"
fi
if [ "${1:-}" = "--poses" ]; then
    shift
    "${PYTHON:-python3}" -B "$HERE/verify_poses.py" "$@"
elif [ "${1:-}" = "--revision" ]; then
    shift
    "${PYTHON:-python3}" -B "$HERE/verify_revision.py" "$@"
else
    "${PYTHON:-python3}" -B "$HERE/verify_swing.py" "$@"
fi
