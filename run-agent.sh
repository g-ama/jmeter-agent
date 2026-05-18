#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

./venv/bin/python -m agent run --threads 10 --duration 30
