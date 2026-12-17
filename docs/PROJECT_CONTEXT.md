# Aphelion — Project Context (living doc)

_Last updated: 2026-12-17 (cloud worker renders shots in parallel; final 48 samples; laptop GPU worker). Read this first when picking up work._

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

## Hosting decision in progress: serverless, ~$0–1/mo
Agreed direction, waiting on the owner's answers before starting:
- Website: S3 + CloudFront (as today). API: Flask on **AWS Lambda** (adapter), **free Postgres** (Supabase suggested),
  EventBridge Scheduler in place of APScheduler, media in S3.
- **Rendering on GitHub Actions.** The repo is public, so runners are free and unlimited; private would give 2,000 min/mo.
  Claude runs in Actions with `CLAUDE_CODE_OAUTH_TOKEN` (from `claude setup-token`).
- Changing the language (Node/Next) does **not** lower cost. Pay-per-use hosting does.
- Owner must answer: public or private repo · Supabase or Neon · migrate old data or start fresh · retire EC2/Render ·
  AWS access as (a) a scoped deploy role via CloudFormation + GitHub OIDC or (b) the owner runs the commands.
- Owner must provide (into secret stores, never chat): Claude OAuth token, Postgres URL, YouTube OAuth, existing app secrets.

## Video direction (from owner feedback, 2026-12-15)
The first demo (text on a gradient) is **not engaging**. The new direction is the **"What if…" timeline** format.
See `docs/VIRAL_RESEARCH.md` for the reference analyses and the research plan.
- Needs: a full-screen visual every scene (stock footage via Pexels/Pixabay, and/or AI images via Cloudflare Workers AI FLUX),
  a time counter HUD, a forward-moving story, music, a hook frame fully visible at 0.0s, and a loop ending.
- Monetisation reality: Shorts ad revenue is ~$0.03–0.07 per 1k views. Real money comes from affiliate links, sponsors, long-form compilations and your own products.
- Owner to decide: niche · language (EN / Hindi / Hinglish) · image source (Pexels key / Cloudflare account / Pollinations).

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

## Research (2026-12-16)
- `studio/research/` collects Shorts stats via YouTube Data API (collect / track / analyze). Data stays local (`studio/research/data/`, gitignored). Findings in `docs/VIRAL_RESEARCH.md`.
- Video design rules from viral frames: `docs/VIDEO_DESIGN.md` (tool: `./research.sh frames`).
- New video design is live in the engine (see `docs/VIDEO_DESIGN.md` → Status). Approved videos auto-schedule at ~6 PM IST.
- **Decision (2026-12-16): own 3D animation with Blender** (Zack D. Films genre, our own look). Blender runs headless from scripts; the owner never opens it. `studio/blender/`: `character.py` (our presenter "Ari", built from MakeHuman CC0 assets via the MPFB extension), `studio.py` (blue studio, lights, camera). Motion: CMU mocap library (free, ~2,600 clips) retargeted onto our rig. Pictures from outside (Pollinations) are only a fallback now.
- **3D Phase 1 done (2026-12-16):** tested on Blender 5.3.1, the same version as the laptop. `./setup3d.sh` (one time: MPFB + MakeHuman CC0 assets + CMU mocap → test render). `./render3d.sh <shot.json> --quality draft|preview|final [--check N]`: draft = Cycles 25%, ~3.5 s/frame on CPU; preview/final = Eevee on GPU (auto), Cycles if there's no GPU. `--check N` renders N frames into one `check.jpg` for review. Kit: `studio/blender/{render,quality,scenes,camera,studio,character}.py`; scenes and camera moves are registries (add one = one function). **2026-12-17:** final = Cycles 48 samples (adaptive + denoiser), about 1/3 the time of 128 with near-identical output. Laptop (NVIDIA T550) renders on GPU via `studio/worker.sh` with STUDIO_ENGINE=3d. Cloud worker (`worker.yml`) now splits a 3D topic into one GitHub runner per shot (`pipeline/farm_worker.py`: plan → shot × N → finish), so a film takes about as long as its slowest shot.
- **3D Phase 2 in progress:** `blender/motion.py` retargets CMU mocap onto our rig (verified: bone directions match the source within a few degrees, with ground-snap so feet stay on the floor). `pipeline/brand.py` makes the branded shirt (yellow tee + placeholder "A / APHELION" logo; drop `studio/assets/brand/logo.png` to use the real logo). Look: saturated blue studio (Standard view transform), warmer skin.
- **3D Phase 2 (2026-12-16):** the character acts. `motion.perform(arm, [("walk", 2.4), ("hands_head", 2.5), ...])` chains real mocap clips with blending and keeps them continuous and facing the camera. `blender/motions.json` = the action library (12 actions, picked from stats + stick-figure audition); `motions_catalog.json` = measured stats for all 2,543 CMU clips (to add actions later). `face.py` = 52 CC0 ARKit face units: 9 expressions, blinks, lip-sync from voice loudness. Shot JSON: `characters[].perform = [[action, seconds, expression], ...]`. Gate clip: `data/shots/gate2.json`.
- **3D Phase 3 (2026-12-16, in progress):** `camera.py` = auto-framing follow camera (frame: wide/full/medium/closeup/macro; move: static/push_in/pull_out/orbit/rise/crash_zoom/handheld; real DOF on close framings; frames several characters together). `env.py` = procedural environments (outdoor sky+ground, space+planet) and the x-ray look (glass skin + our own glowing skeleton riding the rig). Scenes: studio, xray, outdoor, space, versus. Samples: `data/shots/kit_*.json`.
- **Rendering speed (decided 2026-12-16):** no 4K; master = crisp 1080x1920. Final = path traced (Cycles) with denoiser, adaptive sampling and persistent data; Eevee ray-traced is the fast option for studio shots (A/B to confirm). A shot can force `"engine": "CYCLES"`. Frames render in resumable chunks (`pipeline/chunks.py`) so one video can split across machines: laptop GPU + free GitHub Actions (`.github/workflows/render.yml`, 20 runners) + free Kaggle GPU (planned). Target: 10 videos/day at $0.
- **3D Phase 5 (2026-12-16, built, untested end to end):** `prompts/film.md` (Claude writes a ~1 KB shot list from the kit only) → `pipeline/film.py` (validate → voice per shot → voice-led shot timing → Blender per shot, cached by content hash → concat → calm word-timed ASS captions + labels → foley cues + ducked music → MP4 + post meta). Proof spec: `data/films/gum.json`. Sound kit (`studio/audio/`) is built by Phase 4.

## Hosting decision (2026-12-16): Oracle Always Free, no AWS
- AWS access is gone. `infra/aphelion.yaml` (CloudFormation) and the `aphelion` stack + EC2 remain in AWS account 888150388431 until someone with access deletes them (~$8.5/mo for EC2 until then).
- New target, $0: one Oracle Always Free ARM VM (Mumbai, ≤4 OCPU / 24 GB / 200 GB) runs API + website (one Docker image, same origin) behind Caddy with free HTTPS on `<ip-dashes>.sslip.io` (`infra/oracle/`). APScheduler runs in-process (`SCHEDULER_MODE=thread`).
- Database: Supabase free Postgres (project `aphelion`, ap-south-1, transaction pooler). Rendering: Kaggle GPU + GitHub Actions + laptop.
- Cost guard: `infra/oracle/free_guard.py` runs daily and before every deploy; anything outside Always Free is stopped and the run fails (email). Never upgrade the Oracle account to Pay As You Go.
- Deploy: `.github/workflows/deploy.yml` → SSH to the VM, write `/opt/aphelion/.env` from GitHub secrets, `docker compose up -d --build`.
- House rule: no AI-tool attribution (no "Claude" trailers/footers) in commits, PRs or docs meant for others.

## Secrets (2026-12-16)
- Source of truth on the laptop: `secrets.local.env` (git-ignored, mode 600), managed by `scripts/secrets.sh` (fill / set / list / push → GitHub Actions secrets).
- Decisions: start fresh on the new database (no data migration from AWS); no git history rewrite.

## Server size and scale path (2026-12-17)
- Mumbai's free ARM (A1) servers are usually out of capacity, so we start on the **free AMD micro** (1 OCPU, 1 GB RAM, 50 GB disk): `SIZE=micro bash create.sh` in Oracle Cloud Shell.
- The app image is built by GitHub Actions and pushed to `ghcr.io/withaphelion-afk/aphelion`; the server only pulls and runs it (no builds on 1 GB). Memory limit is set from the machine's RAM.
- Scale path, no code changes:
  1. Get an ARM server when capacity frees (`OCPUS=4 MEM=24 bash create.sh`), add `linux/arm64` to the build platforms, point `ORACLE_HOST` at it.
  2. Keep the micro as a spare / health-check box (2 micros allowed free).
  3. Outgrow free: same image runs on any Docker host (e.g. Hetzner ~EUR 4/mo); only `ORACLE_HOST`/`ORACLE_SSH_KEY` change.
- Rendering never runs on this server (Kaggle GPU, GitHub Actions, laptop).

## Hosting now: Render free (2026-12-17)
- Oracle Mumbai had no free capacity (ARM or AMD), so the app goes live on **Render's free plan** (`render.yaml`, Docker, Singapore). Oracle stays as an upgrade path (same Docker image).
- Scheduler: `SCHEDULER_MODE=external`; GitHub Actions `tick.yml` calls `POST /events` every 10 min (also keeps the service awake). Secrets `APP_URL`, `TICK_SECRET`.
- Media: Supabase Storage via its S3 API (`MEDIA_BACKEND=object`, bucket `aphelion-media`, `S3_ADDRESSING_STYLE=path`); Render's disk is wiped on restart.
- Values go to Render with `./scripts/secrets.sh render` (needs `RENDER_API_KEY`, `RENDER_SERVICE_ID` in `secrets.local.env`).
- Limits: 512 MB RAM, cold start ~30 s after idle, 750 free hours/month (enough for one service 24/7).
- Deploys: every merge to main triggers a Render deploy from GitHub Actions (`deploy.yml`, job `render`); the API-created service has no GitHub link of its own.
- Sign-in (2026-12-17): Clerk is off; one owner signs in with email + password (`/api/auth/login`, `OWNER_EMAIL`, `OWNER_PASSWORD_HASH` = pbkdf2 hash). Set with `./scripts/secrets.sh owner`, then `render`.
- Secrets sync: `./scripts/secrets.sh sync` = pull live values from Render into `secrets.local.env`, then push all to GitHub. `set`/`owner` send app values straight to Render.
