# Starting again on a new machine

Everything runs in the cloud already; a machine is only needed to develop, or to render on its own GPU.

## 1. Get the code and set it up (Ubuntu, ~15 min)
```bash
git clone https://github.com/withaphelion-afk/Aphelion.git && cd Aphelion && bash scripts/bootstrap.sh
```
Add `WITH_3D=1` in front of `bash` to also install Blender and the 3D kit (~1 GB).

## 2. Secrets (never in git)
- **Easiest:** copy `secrets.local.env` from the old machine into the repo folder, then `./scripts/secrets.sh sync`.
- **From scratch:** `./scripts/secrets.sh set RENDER_API_KEY`, add `RENDER_SERVICE_ID=srv-dchrvalbedkc73804qtg`, then `./scripts/secrets.sh pull`. Render is the source of truth for app values.
- Log in once: `claude` (Claude plan) and `gh auth login` as **withaphelion-afk**.

## 3. Where things live
| What | Where |
|---|---|
| Live app (website + API) | Render free: https://aphelion-6tor.onrender.com (service `srv-dchrvalbedkc73804qtg`) |
| Database + video storage | Supabase project `wuunuaroerfjubxrxuod` (Mumbai), bucket `aphelion-media` |
| Deploys | every merge to `main` → GitHub Actions → Render (`deploy.yml`) |
| Scheduled posts | GitHub Actions every 10 min (`tick.yml`) |
| Top-10 ideas | GitHub Actions daily 09:00 IST (`scout.yml`) → /studio |
| Rendering approved topics | GitHub Actions every 30 min (`worker.yml`), or `studio/worker.sh` locally |
| Secrets for Actions | GitHub repo secrets (`./scripts/secrets.sh push`) |
| Project context for Claude | `CLAUDE.md`, `docs/PROJECT_CONTEXT.md` |

## 4. Run locally (optional)
```bash
.venv/bin/python -m backend.app          # API on :5000
cd frontend && npm run dev               # website on :5173
cd studio && ./worker.sh                 # render approved topics on this machine
```
