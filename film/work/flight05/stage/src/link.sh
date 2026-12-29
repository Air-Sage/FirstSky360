#!/bin/bash
set -e
cat src/m_*.metal >src/flight.metal
COMPILE=1 work/flight 2048 0 1 1 2 >/dev/null
