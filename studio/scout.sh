#!/usr/bin/env bash
# ./scout.sh [--geo IN] [--top 6]   → ranked topics; then ./make.sh --pick 1
cd "$(dirname "$0")" && exec .venv/bin/python -m pipeline.scout "$@"
