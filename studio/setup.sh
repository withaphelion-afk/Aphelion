#!/usr/bin/env bash
# One-time setup: python venv, voice models, node deps. Safe to re-run.
set -euo pipefail
cd "$(dirname "$0")"
python3 -m venv .venv
.venv/bin/pip install -q --upgrade pip
.venv/bin/pip install -q -r requirements.txt
mkdir -p .models
for f in kokoro-v1.0.onnx voices-v1.0.bin; do
  [ -f ".models/$f" ] || curl -L --fail -o ".models/$f" "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/$f"
done
(cd video && npm install)
.venv/bin/python -m pipeline.sfx
echo "✔ setup done. Try: ./make.sh --spec data/demo.json"
