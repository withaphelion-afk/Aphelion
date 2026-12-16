# Video design rules (from viral Shorts frames)

Source: `studio/research/frames.py` contact sheets (thumbnail plus the frames at 25/50/75%) of the top 24 Shorts by views and the top 24 outliers (views ÷ subs > 300×), 2026-12-16.
Re-run: `cd studio && ./research.sh frames --set outliers`. One sheet covers 6 videos, which is cheap to review.

## What every winner does
1. **Full-bleed picture every second.** There are no plain backgrounds: real footage, 3D, or a cartoon scene fills 100% of the 9:16 frame.
2. **A new shot every 1.5–3s.** All 4 sampled frames differ in almost every video.
3. **Captions of 1–3 words, ALL CAPS, heavy sans, white with a black stroke.** One keyword is coloured (yellow, or red/orange). They sit at **~65–75% of the height** (lower middle), not at the bottom edge.
4. **Big number callouts:** a huge italic yellow stat ("108 KM/H → 0 INSTANTLY", "≈ 4 KG OF TNT"), each one a payoff.
5. **HUD and annotations:** timer chips ("10 sec"), gauges ("IN YOUR ARM 16.3 MJ"), **red arrows**, highlight circles and **pill labels** (red rounded "PROLOGUE ONLY"). These make it feel like a game or an explainer.
6. **The thumbnail frame is a title card:** the question in big two-tone text at the top ("WHAT IF LUCIA / MEETS JASON EARLY?") plus a "?" icon or an arrow.
7. **A persistent question header** at the top in two-tone text, kept on screen for the whole video in explainer formats ("HOW DOES MAGNETIC FIELD FORM?").
8. **A recurring character.** Simple cartoon stick characters (round head, dot eyes, one prop) carry 4 of the top 12 outliers (money, history, bridge, war). Emoji-faced objects (smiling planets, angry teeth) are common too. They're cheap, reusable and brandable.
9. **A face-cam host** (FactoHolic) is the big-channel style. We skip it: we're faceless.

## What we build (reusable components, so Claude only fills JSON)
| Component | Rule it serves |
|---|---|
| `Bleed`: image/footage layer with Ken Burns, parallax, cut every 1.5–3s | 1, 2 |
| `Punch` captions: 1–3 words, caps, stroke, keyword colour, y≈70% | 3 |
| `BigStat`: huge italic number with an arrow ("→ 0") | 4 |
| `Hud`: timer chip, gauge bar, pill label, arrow, circle highlight | 5 |
| `TitleCard` frame 0 plus `Header` (persistent question) | 6, 7 |
| `Mascot`: SVG character rig (expressions, props, poses) plus emoji-faced objects | 8 |

Visual sources (free): Pexels/Pixabay footage, Cloudflare Workers AI / Pollinations images, and our own SVG mascot.

## Status (2026-12-16): built
- `Bleed` (picture + Ken Burns + a virtual cut every 2.2s), `HudLayer` (pill/chip/arrow/circle/gauge), `Header`, punch `Captions` (1–3 words, y≈68%, keywords = *accent* words + numbers), `TitleCard` hook (readable at frame 0, "?" badge), `BigStat`, `Punch`.
- Pictures: `studio/pipeline/images.py`. Pollinations, free with no key, 1 image every ~45s per network, cached in `studio/.cache/img/` by prompt. A repeated prompt reuses the same picture (loop ending). `POLLINATIONS_TOKEN` in `studio/.env` lifts the limit.
- Post metadata: `studio/pipeline/meta.py` enforces title ≤ 8 words and ≤ 1 emoji, a 1–2 sentence description, and 2 topic hashtags + #Shorts.
- Approve video → auto-scheduled at the next free evening slot (18:00, 18:30, 17:30, 19:00… IST) per platform (`next_slot` in `backend/api/studio_routes.py`).
- Demo spec: `studio/data/india-jump.json` ("What if all of India jumped at once?").

## Reference study: Zack D. Films (30M subs, 85B views; 2026-12-16)
Data: top 50 videos have a median of 68M views and a median length of 31s (range 24–74). The last 100 videos have a median of 4.9M views and a median length of 35s.
Frames (top 12):
- **Realistic 3D**: a human character, x-ray/cutaway anatomy (veins, throat, bone), macro close-ups (teeth, hand, glue), physical "what happens if" demos (armor vs bullet, cars stacked on a bone).
- **Clean studio look**: a plain blue gradient backdrop or a simple ground plane. One subject in focus with no clutter. Brand text on the character's shirt.
- **Captions are calm**: 1–3 lowercase white words, regular weight, soft shadow, at ~75% height. This is not the punch style; the visuals carry the video.
- **Titles**: a question or "X Explained" + one emoji at the end (🤔 😟 😨). Body/medical, everyday-mishap and survival topics dominate.
- **Sound (general knowledge, not measured)**: a steady, quick narrator, heavy foley (squish, crack, pop, splash, whoosh synced to each action), light music underneath.
Takeaway: a single 3D subject on a clean backdrop + a cutaway reveal + synced foley. We will build OUR OWN character and look in this genre, not copy theirs.
