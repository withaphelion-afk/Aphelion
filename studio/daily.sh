#!/usr/bin/env bash
# Daily automation (cron): learn from stats → scout & push topics → render anything approved.
# crontab -e →  30 9 * * * /path/to/Aphelion/studio/daily.sh >> /path/to/Aphelion/studio/runs/daily.log 2>&1
set -u
cd "$(dirname "$0")"
export PATH="$HOME/.local/bin:/usr/local/bin:$PATH"
PY=.venv/bin/python
echo "=== $(date) ==="
$PY -m pipeline.learn || echo "learn failed"
$PY -m pipeline.scout --push || echo "scout failed"
$PY -m pipeline.worker --once || echo "worker failed"
