#!/usr/bin/env bash
# Keep running: renders every topic you approve in Aphelion /studio.
cd "$(dirname "$0")" && exec .venv/bin/python -m pipeline.worker "$@"
