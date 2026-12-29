#!/bin/bash
set -e
clang++ -O3 -std=c++17 -fobjc-arc -framework Metal -framework Foundation -framework CoreGraphics -framework ImageIO src/flight.mm -o work/flight
