#!/bin/sh
# Build the flight model natively against a fake DCS and run its tests. Needs only clang++ (or g++).
#   ./run.sh           the tests
#   ./run.sh turn      turn performance by fuel load
set -e
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$here/../../.." && pwd)
out=${TMPDIR:-/tmp}/f22-efm-test
name=test_flight_model
[ "$1" = turn ] && name=turn_performance
${CXX:-clang++} -std=c++20 -O1 -fsanitize=undefined -w "-D__declspec(x)=" -D_USE_MATH_DEFINES -DNOMINMAX \
    -I"$here/stubs" -I"$root/EFM/include" -I"$root/EFM/source" "$here/$name.cpp" -o "$out-$name"
"$out-$name"
