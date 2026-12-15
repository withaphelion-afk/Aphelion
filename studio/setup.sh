#!/usr/bin/env bash
# One-time setup: python venv, voice models, node deps. Safe to re-run.
set -euo pipefail
cd "$(dirname "$0")"
python3 -m venv .venv
.venv/bin/pip install -q --upgrade pip
.venv/bin/pip install -q -r requirements.txt
mkdir -p .models
# Expected sizes: re-download anything missing or partial (an interrupted download breaks the voice step).
declare -A SIZE=([kokoro-v1.0.onnx]=325532387 [voices-v1.0.bin]=28214398)
for f in "${!SIZE[@]}"; do
  if [ "$(stat -c %s ".models/$f" 2>/dev/null || echo 0)" != "${SIZE[$f]}" ]; then
    echo "downloading $f"
    curl -L --fail --retry 3 -o ".models/$f.part" "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/$f"
    mv ".models/$f.part" ".models/$f"
  fi
done
(cd video && npm install)
.venv/bin/python -m pipeline.sfx
echo "✔ setup done. Try: ./make.sh --spec data/demo.json"
