# Viral Research: why short videos blow up, and how we copy the *process* (not the content)

Kept in sync per `CLAUDE.md`. Add every reference analysis and learning here.

## Reference analyses

### R1: "What If All Humans Disappeared? 🌍 10 Million Years in 73 Seconds" (What If Episodes)
Source: youtube.com/shorts/aNiQ85XLS8c. Analysed from the title and thumbnail only; the video itself can't be watched by tooling.
- **Visuals:** a cinematic AI-generated image in every scene (overgrown city, red suspension bridge), slow camera motion implied.
- **Retention device:** a big time counter (`+100 YEARS`) plus a small HUD panel ("TIME WITHOUT HUMANS · 78 YEARS"). Viewers stay to reach the end of the timeline.
- **Structure:** a forward-moving timeline, 1 day → 10 million years. Each step is a mini payoff.
- **Text:** serif, documentary tone; short caption sentences ("Bridges fall. Steel towers rust and fall.").
- **Title formula:** universal "What if" question + emoji + **specific promise** ("10 Million Years in 73 Seconds").

### R2: "What if Humans Disappear Tomorrow?" (Cosmos Chronicles)
Source: youtube.com/shorts/h1J3rrMjGbQ. Analysed from the title and 4 thumbnail frames.
- **Same topic as R1, different production.** The topic is proven; the style is interchangeable.
- **Visuals:** **real stock footage** (stray dogs in an empty street, top-down skyscrapers, open ocean), full-bleed.
- **HUD:** small top label "After **1 Week**" / "After **100 Years**" / "After **2,000,000 Years**", with the number in **yellow**.
- **Captions:** centre, bold rounded font, white with dark stroke, 2–4 words ("after just 1 Week", "in the Atmosphere").
- **Thumbnail/first frame:** an annotated photo, with a yellow arrow and label "After 500 years" and the headline "All Humans Disappeared!" in yellow-on-dark.
- **Tags:** `#space #earth #humans` (broad, few).

### Patterns so far
1. **Proven topic > novel topic.** Two channels, same "humans disappear" idea, both viable.
2. **Timeline counter = built-in retention loop.** Curiosity about the final step.
3. **Every second has a real image.** Never text-only.
4. **The number is the hero.** It changes every scene and is highlighted in colour.
5. **Low production cost:** stock footage *or* AI stills, narration, captions. Very automatable.

### Gap vs our first demo
Our demo was text-only on a gradient, its first frame faded in from blank, and it had no music, no timeline and no visual subject. Fix list: `docs/PROJECT_CONTEXT.md` → Video direction.

## Research plan: what makes 1M / 10M / 100M-view Shorts go viral

**Goal:** a data-backed playbook (`studio/playbook/playbook.md`) and topic bank, so we produce in formats already proven to work.

**Data (free, ToS-safe):**
- **YouTube Data API v3** (free API key, 10k units/day): search Shorts per niche keyword (`videoDuration=short`, ordered by `viewCount`),
  then `videos.list` for views, likes, comments, duration, publish date, title, tags, description; `channels.list` for subscriber count.
  Buckets: **1M–10M, 10M–100M, 100M+**. Store in `studio/research/data/*.jsonl`.
- **Thumbnails plus the 3 auto-frames** (`hq1/2/3.jpg`) for each video, used as a visual sample of the opening, the middle and later frames.
- **Captions/transcripts** only where the owner has made them public through the API. We do **not** download videos (YouTube ToS).
- Instagram: there is no public API for other accounts' Reels, so we sample manually (the owner pastes links; we analyse the metadata).

**Analysis (Claude via `claude -p`, on the plan):**
- Per video: hook pattern (question / shock number / "what if" / list), title formula, visual style (AI / stock / screen / face),
  HUD/counter use, caption style, length, topic category, emotional trigger (fear, awe, curiosity, nostalgia, money), and an **outlier score** = views ÷ channel subscribers
  (a high ratio means the *format* went viral, not the channel's existing audience).
- Across buckets: which features rise from 1M → 100M, which niches are over- or under-supplied (especially Hindi/India), best lengths, best title formulas.
- Output: `docs/VIRAL_RESEARCH.md` (findings), `studio/playbook/playbook.md` (rules the script writer follows), `studio/research/topic_bank.json`.

**Then practice (same steps, our own content):**
1. Pick the top 3 formats by outlier score.
2. Build one Remotion template per format (e.g. `timeline` first).
3. Produce 10 videos per format and post them (private → public).
4. `learn.py` compares our stats against the benchmarks, then we keep the winners and drop the losers.

**Needs from the owner:** a YouTube Data API key (Google Cloud → APIs → YouTube Data API v3 → API key) in `studio/.env` as `YOUTUBE_API_KEY`, plus a niche/keyword list.

## Sweep 1 findings (2026-12-16, 1,798 Shorts, 16 keywords EN+HI, YouTube Data API)
Correction: R1 (aNiQ85XLS8c) has only ~1.3k views — not a viral reference. R2 (h1J3rrMjGbQ) has ~646k.

- **Length:** 1M+ winners median 50–60s (not 15s). Small videos skew 40s.
- **Titles get shorter as views rise:** median 13 words (<100k) → 7–8 (10M+). Hashtag spam drops (73% → 31% → 0%).
- **Engagement:** likes per 1k views rise with bucket (14.6 → 23.7). Hook quality = likes.
- **"What if" is the strongest keyword:** median 4.6M views for top results; then science facts 2.8M, "what would happen if" 1.7M, history 1.6M.
- **Hindi script lags in this sample** (क्या होगा अगर 146k, रोचक तथ्य 27k), but small Hindi/Bengali/Telugu channels hit 1–14M as outliers → open lane, needs strong visuals.
- **Money facts underperform** (87k median).
- **Outliers (views ÷ subs > 1000×) prove format beats audience:** tiny channels hit millions with: absurd "What if" scale questions (148 crore Indians in one plane/train), "why does X" everyday mysteries (tanker chain, bridge too short), pop-culture what-ifs (GTA 6, Marvel), history tricks (1000 dummies army).
- **When (IST, 1M+):** posts cluster 17:00–20:00 (peak 18:00); weekday barely matters (Wed–Sat slightly ahead).
- **Big-channel template (FactoHolic, 23.8M subs, 8 of top 25):** "What if <cosmic thing>" + 😱, 45–90s, 3D animation, single emoji title.

### Rules for our scripts (→ playbook)
1. Title ≤ 8 words, one curiosity question, ≤ 1 emoji, ≤ 2 hashtags.
2. Target 45–60s with a story arc (timeline or escalating stakes).
3. Prefer "What if…" / "Why does…" with a concrete, absurd scale or Indian angle.
4. Publish 17:30–18:30 IST.

Re-run: `cd studio && ./research.sh collect && ./research.sh analyze` (needs `YOUTUBE_API_KEY` in `studio/.env`; one sweep ≈ 4.9k of 10k daily units). Growth tracking: `./research.sh track --discover` daily.
