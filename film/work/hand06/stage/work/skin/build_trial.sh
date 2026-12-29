#!/bin/zsh
set -e
export PATH=/opt/homebrew/bin:$PATH
clang++ -std=c++17 -fobjc-arc -O1 -I../../src src/flight.mm -framework Foundation -framework Metal -framework CoreGraphics -framework ImageIO -o work/flight
clang++ -std=c++17 -O1 -I../../src src/center.cpp -o work/center
