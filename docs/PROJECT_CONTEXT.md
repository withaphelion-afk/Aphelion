# Aphelion — Project Context (living doc)

_Last updated: 2026-12-15. Read this first when picking the project back up._

## What it is
One app, two products. You pick which one on a screen shown before sign-in:
- **Aphelion** (publish): upload → queue/schedule → publish (LinkedIn live; YouTube added; Instagram blocked).
- **Aphelion Studio** (create): trending topic → your approval → AI script → local voice → animated vertical video → your approval → Queue → publish.

## Studio pipeline
```
scout (Google Trends, Wikipedia, HN, Reddit) → Claude ranks → /studio: approve topic
→ worker: claude -p script → Kokoro voice → Whisper captions → SFX/music mix (-14 LUFS) → Remotion 60fps render
→ /studio: review video (approve / redo with notes / discard) → Queue draft → publish (YouTube Shorts)
→ learn.py: YouTube stats + your notes → studio/playbook/playbook.md → better topics & scripts
```
- Code: `studio/` (engine, voice, pipeline), `backend/api/studio_routes.py`, `backend/models/studio.py`,
  `backend/core/publishers/youtube.py`, `frontend/src/pages/Studio.tsx`. Details in `studio/README.md`.
- Claude runs through the **Claude Code CLI on your plan** (`claude -p`, `LLM_PROVIDER=claude-cli`): no API key, no extra billing.
- Video quality levers: `studio/prompts/script.md`, `studio/video/src/components/scenes.tsx`, `studio/video/src/motion.ts`, `studio/pipeline/themes.json`.

## Where things run today
| Part | Where | Deploy |
|---|---|---|
| Backend (Flask) | AWS EC2 `aphelion-backend` (t4g.micro, ap-south-1, Docker) | **Manual**: no CI/CD; merging to `main` deploys nothing |
| Frontend | AWS S3 `aphelion-frontend-888150388431` + CloudFront `d1y5xe17t8nk85.cloudfront.net` | **Manual**: last upload 2026-09-01 |
| Media bucket | S3 `aphelion-media-888150388431` | Exists, unused (`MEDIA_BACKEND=local`) |
| Render / Vercel | `render.yaml`, `vercel.json` present | No Vercel project is linked; Render's state is unverified |
| Studio worker + Claude CLI | Your laptop (Ubuntu, i5-1235U, T550 GPU) | `studio/worker.sh`, `studio/daily.sh` (cron) |

AWS already has a GitHub OIDC provider and a `GitHubAction-AssumeRoleWithAction` role. The repo has no workflow using them yet.

The EC2 and S3 copies run the **old** code. The Studio features (PR #1, merged 2026-12-15) are not deployed to AWS.

## Cost (AWS, Aphelion only)
- Actual (Cost Explorer, tag `Project=Aphelion`, EC2 compute only): **$14.36** from 2026-08-21 to 2026-12-15 (~$4/mo).
- Untagged extras (estimates): public IPv4 ~$3.65/mo and EBS ~$0.75/mo. **Realistic total ≈ $30 so far, ~$8.5/mo.**
- Everything else is $0: Claude (existing plan), Kokoro/Whisper/Remotion (local), YouTube API (free quota), GitHub.
- Planned work: Plan A (AWS backend + laptop worker + S3 media) costs **~$9–10/mo**. Options: t4g.small backend ~$17/mo; render on AWS +$5–15; Claude API instead of plan +$3–10/mo.
- Quick saving: drop the public IPv4 (front the backend with CloudFront or a tunnel), −$3.65/mo. Tag the EBS volume and IP so costs are fully visible.

## Local setup (laptop)
Repo: `/home/saksham-gagneja/Aphelion Codes/Aphelion` (the path has a space, so quote it).
```bash
cd "/home/saksham-gagneja/Aphelion Codes/Aphelion" && git checkout main && git pull
(cd frontend && npm install) && (cd studio && ./setup.sh)
claude   # log in once
.venv/bin/python -m backend.app                       # terminal 1
(cd frontend && npm run dev)                           # terminal 2
(cd studio && ./scout.sh --push && ./worker.sh)        # terminal 3
```
Backend `.env`: `API_ACCESS_KEY`, `SECRET_KEY`, `LLM_PROVIDER=claude-cli`, `INSTAGRAM_USERNAME/PASSWORD` (placeholders, required by settings),
`YOUTUBE_CLIENT_ID/SECRET/REFRESH_TOKEN` (via `python -m backend.youtube_auth`), `YOUTUBE_PRIVACY=private`.
`studio/.env`: `APHELION_URL`, `APHELION_API_KEY` (= backend `API_ACCESS_KEY`).

Open issue: the frontend `npm install` failed silently during first-time setup. The real error has not been captured yet.

## Open decisions / next steps
1. **Deploy target:** keep AWS (EC2 + S3/CloudFront) as the only host? Retire Render/Vercel config if so.
2. **Auto-deploy:** add a GitHub Actions workflow (OIDC role → build frontend → S3 sync + CloudFront invalidation; backend → pull + `docker compose up --build` on EC2 via SSM, which needs the SSM agent and an instance role policy).
3. **Media to S3:** switch rendered videos to `aphelion-media` (the EC2 disk is small).
4. Connect YouTube (OAuth client, refresh token). Start `private`, then `public`.
5. Point the laptop worker at AWS (`APHELION_URL=http://<backend>`) once the backend is redeployed.
6. Instagram: still blocked on Meta App Review, so post manually for now.
7. Housekeeping: delete the unused repos `withaphelion-afk/withaphelion` and `withaphelion-afk/aphelion-studio`; remove stray `~/Aphelion` on the laptop.
8. Video polish: more scene types (charts, maps, timelines, images), a music library, hook-style variety.

## Security notes
- Never paste cloud credentials into chats. Use a read-only role for audits.
- `API_ACCESS_KEY` is full-privilege for the backend. Keep `studio/.env` and the root `.env` out of git (both are ignored).
