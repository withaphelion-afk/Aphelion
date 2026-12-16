#!/usr/bin/env bash
# ./research.sh collect | track [--discover] | analyze [--claude]
cd "$(dirname "$0")" && sub="${1:-analyze}" && shift || true
exec .venv/bin/python -m "research.$sub" "$@"
