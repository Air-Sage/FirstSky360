#!/bin/bash
set -euo pipefail
clang++ -Wno-deprecated-declarations -O3 -std=c++17 -fobjc-arc mirror.mm -framework Foundation -framework AVFoundation -framework CoreMedia -framework CoreVideo -framework CoreText -framework CoreGraphics -framework Metal -o mirror
