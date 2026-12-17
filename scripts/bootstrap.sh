#!/usr/bin/env bash
# One command to set up Aphelion on a fresh Ubuntu machine (safe to re-run).
#   bash scripts/bootstrap.sh            backend + frontend + studio (voice) + secrets
#   WITH_3D=1 bash scripts/bootstrap.sh  also Blender 5.3.1 + the 3D kit
set -euo pipefail
cd "$(dirname "$0")/.."
step(){ echo; echo "▶ $*"; }

step "system packages"
sudo apt-get update -qq
sudo apt-get install -y -qq git curl python3-venv python3-pip ffmpeg unzip >/dev/null
command -v node >/dev/null || { curl -fsSL https://deb.nodesource.com/setup_22.x | sudo -E bash - >/dev/null; sudo apt-get install -y -qq nodejs >/dev/null; }
command -v gh >/dev/null || sudo apt-get install -y -qq gh >/dev/null || echo "  install GitHub CLI manually: https://cli.github.com"
mkdir -p ~/.npm-global && npm config set prefix ~/.npm-global
grep -q npm-global ~/.bashrc || echo 'export PATH=$HOME/.npm-global/bin:$PATH' >> ~/.bashrc
export PATH=$HOME/.npm-global/bin:$PATH
command -v claude >/dev/null || npm i -g @anthropic-ai/claude-code >/dev/null

step "backend (python venv)"
python3 -m venv .venv && .venv/bin/pip install -q --upgrade pip && .venv/bin/pip install -q -r requirements.txt

step "frontend"
(cd frontend && npm install --silent)

step "studio (voice models ~350 MB, sound effects)"
./studio/setup.sh

if [ -n "${WITH_3D:-}" ]; then
  step "Blender 5.3.1 + 3D kit"
  B=blender-5.3.1-linux-x64
  [ -x ~/$B/blender ] || curl -fsSL https://download.blender.org/release/Blender5.3/$B.tar.xz | tar xJ -C ~
  grep -q "BLENDER=" ~/.bashrc || echo "export BLENDER=\$HOME/$B/blender" >> ~/.bashrc
  BLENDER=~/$B/blender ./studio/setup3d.sh
fi

step "secrets"
if [ -f secrets.local.env ]; then
  ./scripts/secrets.sh sync || echo "  sync failed: check gh login (withaphelion-afk) and RENDER_API_KEY"
else
  echo "  No secrets.local.env. Copy it from your old machine (never from git), or rebuild it:"
  echo "    ./scripts/secrets.sh set RENDER_API_KEY   (render.com → Account → API keys)"
  echo "    echo RENDER_SERVICE_ID=srv-dchrvalbedkc73804qtg >> secrets.local.env"
  echo "    ./scripts/secrets.sh pull                 (pulls every app value from Render)"
fi
grep -qs "^APHELION_URL=" studio/.env || {
  K=$(grep -s '^API_ACCESS_KEY=' secrets.local.env | cut -d= -f2- || true)
  printf 'APHELION_URL=https://aphelion-6tor.onrender.com\nAPHELION_API_KEY=%s\n' "$K" >> studio/.env; chmod 600 studio/.env; }

step "done"
echo "  Log in once:  claude   and   gh auth login (as withaphelion-afk)"
echo "  Live app:     https://aphelion-6tor.onrender.com"
echo "  Local run:    see docs/NEW_MACHINE.md"
