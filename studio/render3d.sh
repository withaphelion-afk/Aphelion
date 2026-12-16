#!/usr/bin/env bash
# ./render3d.sh data/shots/phase1.json [--quality draft|preview|final] [--check 6]
cd "$(dirname "$0")" && exec .venv/bin/python -m pipeline.blender "$@"
