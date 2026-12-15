# Aphelion Studio (studio/)
Trending topic → your approval → animated video → your approval → YouTube + Instagram. Runs locally on Linux.

## Step 1: video engine (done)
```bash
cd studio/video && npm install
npm run studio   # live preview in browser
npm run render   # → video/out/video.mp4 (1080x1920, 60fps)
```
Every video = one JSON file (`studio/data/*.json`) validated by `studio/video/src/schema.ts`.
New look = new component in `studio/video/src/components/` + one line in the registry in `Main.tsx`.

## Roadmap
1. ✅ Video engine (Remotion components + scene schema)
2. Voice engine: Kokoro TTS + faster-whisper captions (`studio/voice`)
3. Script writer via `claude -p` (`studio/prompts`, `studio/pipeline`)
4. Approvals in the Aphelion app (`/studio` page)
5. Trend scout + ranker
6. Publishers (in Aphelion `backend/`)
7. Analytics → `studio/playbook` learning loop
