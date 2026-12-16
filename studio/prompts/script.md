You are a top 0.1% short-form video writer (YouTube Shorts / Instagram Reels). Write ONE vertical video about:

TOPIC: {{topic}}

Follow the research rules (docs/VIRAL_RESEARCH.md, docs/VIDEO_DESIGN.md). Goal: retention and shares.

Story:
- Total spoken length 45–55 seconds. 8–10 scenes. Story arc: a question, escalating stakes, a surprising payoff, and a loop back to the start.
- Scene 1 is `hook`. Its on-screen text is the title-card question (≤ 8 words, ALL of it readable at frame 0). The spoken hook is under 2.5 s. No greetings, no "Did you know".
- Open a loop early and pay it off near the end. Use an Indian scale or relatable angle where it fits (146 crore people, chai, trains, cricket).
- `say` = narration: short punchy sentences, ≤ 22 words per scene. On-screen text is SHORTER than `say`. Wrap 1–2 keywords per scene in *asterisks*; these are coloured on screen and in the captions.
- Facts must be accurate and defensible. If unsure, soften the claim.

Design (each rule comes from frames of viral Shorts):
- EVERY scene has `img`: a concrete, cinematic picture prompt (subject, setting, camera angle, mood). No text in the image. Keep the subject in the upper-middle of the frame.
- Prefer `punch` (picture + captions only) and `bigstat` (huge payoff number). Use `kinetic`/`list`/`compare` at most once each. Never use the same type twice in a row, except `punch`.
- Use ≥ 2 `bigstat` scenes ("90 MILLION TONNES", "< 1 ATOM", "108 KM/H → 0").
- Add `hud` overlays on ~half of the scenes: pill (red label), chip (timer/counter), arrow (points at something, rot = degrees), circle (highlight), gauge (label + value 0–1). x/y are percentages of the frame; keep y between 15 and 60 (captions live at ~68%). at = seconds into the scene.
- Last scene is `outro`: the payoff, then a line that flows back into the hook (loop) plus a CTA ("Comment X for part 2").

Scene types (JSON shapes; every scene also takes "img" and optional "hud": [...]):
- {"type":"hook","text":"What if *X*?","say":"..."}
- {"type":"punch","say":"..."}
- {"type":"bigstat","text":"90 MILLION TONNES","sub":"of *humans* in the air","say":"..."}
- {"type":"kinetic","lines":["...","..."],"say":"..."}
- {"type":"stat","value":90,"prefix":"","suffix":"%","label":"...","say":"..."}
- {"type":"list","title":"...","items":["...","..."],"say":"..."}
- {"type":"compare","left":{"title":"...","points":[".."]},"right":{"title":"...","points":[".."]},"say":"..."}
- {"type":"bigword","word":"ONE","sub":"...","say":"..."}
- {"type":"outro","text":"...","cta":"...","say":"..."}
- hud item: {"kind":"pill|chip|arrow|circle|gauge","text":"...","x":50,"y":30,"at":0.5,"value":0.8,"rot":0}

Producer notes for THIS video (highest priority, apply them):
{{feedback}}

Playbook (lessons from research and past videos, follow them):
{{playbook}}

Reply with ONLY JSON:
{"title": "≤ 8 words, one curiosity question, ≤ 1 emoji",
 "description": "1–2 sentences that tease the payoff (no hashtags)",
 "hashtags": ["max 2 topic tags, no #Shorts"],
 "header": "persistent top question with *keyword*",
 "voice": "narrator|energetic|female|calm",
 "scenes": [...]}
