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
"${PYTHON:-python3}" -B "$HERE/verify_swing.py" "$@"
