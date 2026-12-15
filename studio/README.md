# Aphelion Studio (`studio/`)
Topic → script (Claude, on your plan via `claude -p`) → voice (Kokoro, local) → captions (faster-whisper) → SFX + music mix → animated 60fps vertical video (Remotion).
Approve topics and videos in the Aphelion app (`/studio`), then publish from there.

## Setup (once, Ubuntu)
```bash
sudo apt install -y python3-venv ffmpeg
npm i -g @anthropic-ai/claude-code && claude      # log in once with your Claude plan
cd studio && ./setup.sh && cp .env.example .env   # put the backend's API_ACCESS_KEY in .env
```
Backend `.env` (repo root) — add:
```
LLM_PROVIDER=claude-cli          # caption assist + composer on your Claude plan
YOUTUBE_CLIENT_ID=...            # see backend/youtube_auth.py for the 3-minute setup
YOUTUBE_CLIENT_SECRET=...
YOUTUBE_REFRESH_TOKEN=...        # python -m backend.youtube_auth
YOUTUBE_PRIVACY=private          # switch to public once you trust it
```

## Automated flow (with approvals)
```
./scout.sh --push      → ranked topics appear in Aphelion /studio  → you Approve
./worker.sh            → renders approved topics, uploads them     → you Approve → Queue (or Redo with notes)
Queue                  → Publish now / Schedule (YouTube, LinkedIn)
python -m pipeline.learn → YouTube stats → playbook/playbook.md → better topics & scripts next time
```
Run all of it daily: `crontab -e` → `30 9 * * * /full/path/Aphelion/studio/daily.sh >> /full/path/Aphelion/studio/runs/daily.log 2>&1`
(daily.sh = learn → scout --push → render anything approved). Keep `./worker.sh` running too if you want renders within seconds of approving.

## Make a video
```bash
./make.sh "why we forget our dreams"           # full: script → voice → render
./make.sh "why we forget our dreams" --preview # 30fps half-res, ~4x faster for checking
./make.sh --spec data/demo.json                # skip Claude, use a hand-written spec
./make.sh "topic" --voice energetic            # narrator | energetic | female | calm | hindi_m | hindi_f | any Kokoro id
```
Output: `runs/<id>/video.mp4` + `spec.json` (edit and re-render) + `meta.json` (title, caption).
Re-render an edited spec without redoing voice: `node video/render.mjs runs/<id>/spec.json out.mp4`.
Live preview / tweak visuals: `cd video && npm run studio`.

Music: drop royalty-free tracks (YouTube Audio Library, Pixabay) into `assets/music/` — one is picked per video and auto-ducked under the voice.

## Daily flow (today, before Aphelion approval is wired)
```bash
./scout.sh            # prints ranked topics
./make.sh --pick 2    # make the one you like
```

## How it's built (reuse points)
| Piece | File | Extend by |
|---|---|---|
| Scene types | `video/src/components/scenes.tsx` + `schema.ts` + registry in `Main.tsx` | add a component, a schema entry, one registry line, one line in `prompts/script.md` |
| Motion feel | `video/src/motion.ts` | change spring presets once → every video changes |
| Look | `pipeline/themes.json`, `components/Backdrop.tsx` | add a palette |
| Captions | `components/Captions.tsx` | |
| Writing quality | `prompts/script.md` + `playbook/playbook.md` | edit prompt / playbook learns from analytics |
| Voice | `voice/voice.py` `PRESETS` | |
| SFX | `pipeline/sfx.py` (synthesised by ffmpeg, no licences) | |

Text markup: wrap words in `*asterisks*` for the accent colour.

## Roadmap
1. ✅ Video engine: 7 scene types, transitions, word-pop captions, camera motion, grain, progress bar
2. ✅ Voice: Kokoro + whisper captions + broadcast mix (−14 LUFS), SFX
3. ✅ Script writer via `claude -p`
4. ✅ Trend scout (`./scout.sh`: Google Trends, Wikipedia, Hacker News, Reddit) + Claude ranking → `./make.sh --pick 1`. Next: send to Aphelion for approval
5. Studio page in Aphelion: approve topics/videos → queue as drafts
6. YouTube publisher in Aphelion backend
7. Analytics → `playbook/playbook.md`
