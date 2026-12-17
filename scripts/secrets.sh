#!/bin/bash
# Local secret store for Aphelion: one file on YOUR laptop, never in git.
#   ./scripts/secrets.sh            fill in missing values (hidden prompts), saved to secrets.local.env (mode 600)
#   ./scripts/secrets.sh set NAME   change one value
#   ./scripts/secrets.sh push       copy every value to GitHub Actions secrets (needs `gh`, logged in as withaphelion-afk)
#   ./scripts/secrets.sh list       show which names are set (never the values)
#   ./scripts/secrets.sh owner      set the owner sign-in email + password (only a hash is stored)
#   ./scripts/secrets.sh render     copy app values to the Render service and redeploy (needs RENDER_API_KEY, RENDER_SERVICE_ID)
# Multi-line values (OCI_KEY) are stored as a path to the file: OCI_KEY_FILE=/home/you/.oci/key.pem
set -euo pipefail
cd "$(dirname "$0")/.."
F=secrets.local.env; REPO=withaphelion-afk/Aphelion
NAMES="DATABASE_URL SECRET_KEY API_ACCESS_KEY ENCRYPTION_KEY CLERK_SECRET_KEY VITE_CLERK_PUBLISHABLE_KEY VITE_API_URL CORS_ORIGINS TIMEZONE
LLM_PROVIDER NVIDIA_API_KEY NVIDIA_BASE_URL NVIDIA_MODEL INSTAGRAM_USERNAME INSTAGRAM_PASSWORD
CLAUDE_CODE_OAUTH_TOKEN KAGGLE_API_TOKEN KAGGLE_USERNAME
YOUTUBE_CLIENT_ID YOUTUBE_CLIENT_SECRET YOUTUBE_REFRESH_TOKEN YOUTUBE_API_KEY
OCI_TENANCY OCI_USER OCI_FINGERPRINT OCI_KEY_FILE ORACLE_HOST ORACLE_SSH_KEY_FILE
TICK_SECRET APP_URL AWS_ACCESS_KEY_ID AWS_SECRET_ACCESS_KEY RENDER_API_KEY RENDER_SERVICE_ID OWNER_EMAIL OWNER_PASSWORD_HASH"
# Values the Render web service needs (the rest stay on GitHub / the laptop)
APP_NAMES="DATABASE_URL SECRET_KEY API_ACCESS_KEY ENCRYPTION_KEY TICK_SECRET CLERK_SECRET_KEY VITE_CLERK_PUBLISHABLE_KEY CORS_ORIGINS
LLM_PROVIDER NVIDIA_API_KEY NVIDIA_BASE_URL NVIDIA_MODEL YOUTUBE_CLIENT_ID YOUTUBE_CLIENT_SECRET YOUTUBE_REFRESH_TOKEN
AWS_ACCESS_KEY_ID AWS_SECRET_ACCESS_KEY OWNER_EMAIL OWNER_PASSWORD_HASH"
umask 077; touch "$F"; chmod 600 "$F"
git check-ignore -q "$F" || { echo "REFUSED: $F is not git-ignored"; exit 1; }
get(){ grep -m1 "^$1=" "$F" | cut -d= -f2- || true; }
put(){ grep -v "^$1=" "$F" > "$F.tmp" || true; printf '%s=%s\n' "$1" "$2" >> "$F.tmp"; mv "$F.tmp" "$F"; chmod 600 "$F"; }
ask(){ local v; if [[ $1 == *_FILE ]]; then read -rp "$1 (path to file, blank = skip): " v; v="${v/#\~/$HOME}";
       else read -rsp "$1 (hidden, blank = skip): " v; echo; fi; [ -n "$v" ] && put "$1" "$v" || true; }
case "${1:-fill}" in
  fill) for n in $NAMES; do [ -n "$(get $n)" ] || ask "$n"; done; "$0" list ;;
  set)  ask "$2" ;;
  list) for n in $NAMES; do printf '%-28s %s\n' "$n" "$([ -n "$(get $n)" ] && echo set || echo -)"; done ;;
  push) for n in $NAMES; do v=$(get $n); [ -n "$v" ] || continue
          if [[ $n == *_FILE ]]; then gh secret set "${n%_FILE}" -R $REPO < "$v"; else gh secret set "$n" -R $REPO -b "$v"; fi; done ;;
  owner) read -rp "Owner email: " e; h=$(python3 -I backend/utils/owner_login.py) || exit 1; put OWNER_EMAIL "$e"; put OWNER_PASSWORD_HASH "$h"; echo "owner saved (password stored only as a hash)" ;;
  render) K=$(get RENDER_API_KEY); SVC=$(get RENDER_SERVICE_ID); [ -n "$K" ] && [ -n "$SVC" ] || { echo "set RENDER_API_KEY and RENDER_SERVICE_ID first"; exit 1; }
        [ -n "$(get CORS_ORIGINS)" ] || [ -z "$(get APP_URL)" ] || put CORS_ORIGINS "$(get APP_URL)"
        [ -n "$(get TICK_SECRET)" ] || put TICK_SECRET "$(python3 -c 'import secrets;print(secrets.token_urlsafe(32))')"
        for n in $APP_NAMES; do v=$(get $n); [ -n "$v" ] || continue
          python3 -c 'import json,sys;print(json.dumps({"value":sys.argv[1]}))' "$v" | curl -fsS -o /dev/null -X PUT \
            "https://api.render.com/v1/services/$SVC/env-vars/$n" -H "Authorization: Bearer $K" -H "Content-Type: application/json" --data-binary @- \
            && echo "render: set $n"; done
        curl -fsS -o /dev/null -X POST "https://api.render.com/v1/services/$SVC/deploys" -H "Authorization: Bearer $K" -H "Content-Type: application/json" -d '{}' && echo "render: redeploy started" ;;
  *) sed -n 2,8p "$0"; exit 1 ;;
esac
