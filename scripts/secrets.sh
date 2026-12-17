#!/bin/bash
# Local secret store for Aphelion: one file on YOUR laptop, never in git.
#   ./scripts/secrets.sh            fill in missing values (hidden prompts), saved to secrets.local.env (mode 600)
#   ./scripts/secrets.sh set NAME   change one value
#   ./scripts/secrets.sh push       copy every value to GitHub Actions secrets (needs `gh`, logged in as withaphelion-afk)
#   ./scripts/secrets.sh list       show which names are set (never the values)
#   ./scripts/secrets.sh owner      set the owner sign-in email + password (only a hash is stored)
#   ./scripts/secrets.sh render     copy app values to the Render service and redeploy (needs RENDER_API_KEY, RENDER_SERVICE_ID)
#   ./scripts/secrets.sh pull       copy the LIVE values from Render into this file (Render is the source of truth for app values)
#   ./scripts/secrets.sh sync       pull from Render, then push everything to GitHub — run this whenever you are told secrets changed
# `set NAME` / `owner` also send an app value straight to Render, so the laptop and Render never drift.
# Multi-line values (OCI_KEY) are stored as a path to the file: OCI_KEY_FILE=/home/you/.oci/key.pem
set -euo pipefail
cd "$(dirname "$0")/.."
F=secrets.local.env; REPO=withaphelion-afk/Aphelion
NAMES="DATABASE_URL SECRET_KEY API_ACCESS_KEY ENCRYPTION_KEY CLERK_SECRET_KEY VITE_CLERK_PUBLISHABLE_KEY VITE_API_URL CORS_ORIGINS TIMEZONE
LLM_PROVIDER NVIDIA_API_KEY NVIDIA_BASE_URL NVIDIA_MODEL INSTAGRAM_USERNAME INSTAGRAM_PASSWORD
CLAUDE_CODE_OAUTH_TOKEN KAGGLE_API_TOKEN KAGGLE_USERNAME
YOUTUBE_CLIENT_ID YOUTUBE_CLIENT_SECRET YOUTUBE_REFRESH_TOKEN YOUTUBE_API_KEY
OCI_TENANCY OCI_USER OCI_FINGERPRINT OCI_KEY_FILE ORACLE_HOST ORACLE_SSH_KEY_FILE
TICK_SECRET APP_URL AWS_ACCESS_KEY_ID AWS_SECRET_ACCESS_KEY RENDER_API_KEY RENDER_SERVICE_ID OWNER_EMAIL OWNER_PASSWORD_HASH AWS_SESSION_TOKEN"
# Values the Render web service needs (the rest stay on GitHub / the laptop)
APP_NAMES="DATABASE_URL SECRET_KEY API_ACCESS_KEY ENCRYPTION_KEY TICK_SECRET CLERK_SECRET_KEY VITE_CLERK_PUBLISHABLE_KEY CORS_ORIGINS
LLM_PROVIDER NVIDIA_API_KEY NVIDIA_BASE_URL NVIDIA_MODEL YOUTUBE_CLIENT_ID YOUTUBE_CLIENT_SECRET YOUTUBE_REFRESH_TOKEN
AWS_ACCESS_KEY_ID AWS_SECRET_ACCESS_KEY AWS_SESSION_TOKEN OWNER_EMAIL OWNER_PASSWORD_HASH"
umask 077; touch "$F"; chmod 600 "$F"
git check-ignore -q "$F" || { echo "REFUSED: $F is not git-ignored"; exit 1; }
get(){ grep -m1 "^$1=" "$F" | cut -d= -f2- || true; }
put(){ grep -v "^$1=" "$F" > "$F.tmp" || true; printf '%s=%s\n' "$1" "$2" >> "$F.tmp"; mv "$F.tmp" "$F"; chmod 600 "$F"; }
ask(){ local v; if [[ $1 == *_FILE ]]; then read -rp "$1 (path to file, blank = skip): " v; v="${v/#\~/$HOME}";
       else read -rsp "$1 (hidden, blank = skip): " v; echo; fi; [ -n "$v" ] && put "$1" "$v" || true; }
is_app(){ [[ " $(echo $APP_NAMES) " == *" $1 "* ]]; }
rkey(){ K=$(get RENDER_API_KEY); SVC=$(get RENDER_SERVICE_ID); [ -n "$K" ] && [ -n "$SVC" ]; }
rput(){ python3 -c 'import json,sys;print(json.dumps({"value":sys.argv[1]}))' "$2" | curl -fsS -o /dev/null -X PUT \
          "https://api.render.com/v1/services/$SVC/env-vars/$1" -H "Authorization: Bearer $K" -H "Content-Type: application/json" --data-binary @- \
          && echo "render: set $1"; }
redeploy(){ curl -fsS -o /dev/null -X POST "https://api.render.com/v1/services/$SVC/deploys" -H "Authorization: Bearer $K" -H "Content-Type: application/json" -d '{}' && echo "render: redeploy started"; }
case "${1:-fill}" in
  fill) for n in $NAMES; do [ -n "$(get $n)" ] || ask "$n"; done; "$0" list ;;
  set)  ask "$2"; if is_app "$2" && rkey && [ -n "$(get "$2")" ]; then rput "$2" "$(get "$2")"; redeploy; fi ;;
  list) for n in $NAMES; do printf '%-28s %s\n' "$n" "$([ -n "$(get $n)" ] && echo set || echo -)"; done ;;
  push) # Always act as the repo owner's GitHub account, whichever account `gh` has active.
        GH_TOKEN=$(gh auth token -u withaphelion-afk 2>/dev/null) || { echo "run: gh auth login (as withaphelion-afk)"; exit 1; }; export GH_TOKEN
        for n in $NAMES; do v=$(get $n); [ -n "$v" ] || continue
          if [[ $n == *_FILE ]]; then gh secret set "${n%_FILE}" -R $REPO < "$v"; else gh secret set "$n" -R $REPO -b "$v"; fi; done ;;
  owner) read -rp "Owner email: " e; h=$(python3 -I backend/utils/owner_login.py) || exit 1; put OWNER_EMAIL "$e"; put OWNER_PASSWORD_HASH "$h"; echo "owner saved (password stored only as a hash)"
        if rkey; then rput OWNER_EMAIL "$e"; rput OWNER_PASSWORD_HASH "$h"; redeploy; fi ;;
  render) K=$(get RENDER_API_KEY); SVC=$(get RENDER_SERVICE_ID); [ -n "$K" ] && [ -n "$SVC" ] || { echo "set RENDER_API_KEY and RENDER_SERVICE_ID first"; exit 1; }
        [ -n "$(get CORS_ORIGINS)" ] || [ -z "$(get APP_URL)" ] || put CORS_ORIGINS "$(get APP_URL)"
        [ -n "$(get TICK_SECRET)" ] || put TICK_SECRET "$(python3 -c 'import secrets;print(secrets.token_urlsafe(32))')"
        for n in $APP_NAMES; do v=$(get $n); [ -n "$v" ] || continue
          python3 -c 'import json,sys;print(json.dumps({"value":sys.argv[1]}))' "$v" | curl -fsS -o /dev/null -X PUT \
            "https://api.render.com/v1/services/$SVC/env-vars/$n" -H "Authorization: Bearer $K" -H "Content-Type: application/json" --data-binary @- \
            && echo "render: set $n"; done
        curl -fsS -o /dev/null -X POST "https://api.render.com/v1/services/$SVC/deploys" -H "Authorization: Bearer $K" -H "Content-Type: application/json" -d '{}' && echo "render: redeploy started" ;;
  pull) rkey || { echo "set RENDER_API_KEY and RENDER_SERVICE_ID first"; exit 1; }
        curl -fsS "https://api.render.com/v1/services/$SVC/env-vars?limit=100" -H "Authorization: Bearer $K" \
          | python3 -c 'import json,sys;[print(e["envVar"]["key"]+"\t"+e["envVar"]["value"]) for e in json.load(sys.stdin)]' > "$F.pull"
        n=0; while IFS=$'\t' read -r k v; do is_app "$k" || continue; [ "$(get "$k")" = "$v" ] && continue; put "$k" "$v"; echo "pulled $k"; n=$((n+1)); done < "$F.pull"
        rm -f "$F.pull"; echo "pull: $n value(s) updated from Render" ;;
  sync) "$0" pull && "$0" push ;;
  *) sed -n 2,11p "$0"; exit 1 ;;
esac
