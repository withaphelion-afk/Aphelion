#!/usr/bin/env bash
# ./make.sh "topic"            → script with Claude, voice, render
# ./make.sh --spec file.json   → skip the script step
# add --preview for a fast half-res 30fps check
cd "$(dirname "$0")" && exec .venv/bin/python -m pipeline.make "$@"
