#!/bin/bash
set -e
cd "$(dirname "$0")/.."
python3 src/bench.py
clang++ -O3 -std=c++17 -fobjc-arc -framework Metal -framework Foundation src/bench.mm -o work/bench
