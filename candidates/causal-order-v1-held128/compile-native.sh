#!/usr/bin/env bash
set -euo pipefail
lab_nn=${1:?Path to tools/lab-nn at the pinned revision}
torch=${2:?Path to the LibTorch root}
json=${3:?Include directory containing nlohmann/json.hpp}
"${CXX:-g++}" -std=c++23 -O0 -g0 -I"$json" -I"$lab_nn/include" \
    -I"$torch/include" -I"$torch/include/torch/csrc/api/include" \
    native.cpp -L"$torch/lib" -Wl,-rpath,"$torch/lib" -ltorch_cpu -lc10 -o native
