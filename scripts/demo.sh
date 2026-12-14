#!/bin/sh
set -eu

# Check the host before downloading anything. All other tools stay in .tools/.
if ! command -v python3 >/dev/null || ! python3 -c 'import sys; sys.exit(sys.version_info < (3, 10))'; then
    echo "Install Python 3.12 and make python3 available on PATH." >&2
    exit 2
fi
cd "$(dirname "$0")/.."
exec python3 -m scripts.demo
