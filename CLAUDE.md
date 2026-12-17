# CLAUDE.md: read this first

Claude Code reads this file automatically in every session started in this repo.

## Always do
1. **Read `docs/PROJECT_CONTEXT.md` before starting any task.** It is the source of truth for the project's state, hosting, costs, decisions and next steps.
2. For video/content work, also read `docs/VIRAL_RESEARCH.md`, `docs/VIDEO_DESIGN.md` and `studio/playbook/playbook.md`.
3. **Keep the context in sync.** When a task changes the state, a decision, a cost, the hosting, or what we learned:
   - update `docs/PROJECT_CONTEXT.md` (bump the "Last updated" date, then edit the relevant section, and keep it short),
   - add video and viral learnings to `docs/VIRAL_RESEARCH.md`,
   - do it in the same commit/PR as the change.
4. Work on a branch and open a PR. Never push straight to `main`.

## Project in one line
Aphelion = social publishing app (Flask + React). Aphelion Studio (`studio/`) = trending topic → AI script → local voice → animated video → approvals → YouTube.

## Owner constraints
- Lowest possible cost, ideally free. Claude via the owner's plan (`claude -p` / `CLAUDE_CODE_OAUTH_TOKEN`), never paid API keys unless asked.
- Never ask for secrets in chat. They go in GitHub/AWS secret stores or local `.env` files.
- Secrets live in three places, kept in sync: the owner's laptop `secrets.local.env`, Render (source of truth for app values), GitHub Actions. If you change a secret, change it on Render first, then tell the owner to run `./scripts/secrets.sh sync` (pulls from Render into the laptop file, then pushes to GitHub).
- Laptop path has a space: `/home/saksham-gagneja/Aphelion Codes/Aphelion`. Quote it.
- The owner prefers short plans first, then one-paste commands.

## Commands
- Backend tests: `INSTAGRAM_USERNAME=x INSTAGRAM_PASSWORD=x python -m pytest -q tests`. `test_object_backend_fails_loudly_rather_than_silently_losing_media` fails on `main` as well, so it is pre-existing.
- Frontend: `cd frontend && npx tsc -b && npx vitest run`
- Studio demo: `cd studio && ./make.sh --spec data/demo.json --preview`
- New machine setup: `bash scripts/bootstrap.sh`, details in `docs/NEW_MACHINE.md`. Keep both current when setup changes.
