#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
moon fmt --check
moon check --deny-warn
moon test --deny-warn
python3 -m unittest discover -s tests -v
