"""Post metadata from the spec, enforcing the research rules (docs/VIRAL_RESEARCH.md):
title ≤ 8 words, ≤ 1 emoji; description = hook line + 1–2 sentences; max 2 topic hashtags + #Shorts.
Output caption format is what the YouTube publisher expects: first line = title."""
import re

EMOJI = re.compile("[\U0001F300-\U0001FAFF☀-➿]")


def _tag(t: str) -> str:
    return "#" + re.sub(r"[^0-9A-Za-zऀ-ॿ]", "", t.lstrip("#"))


def build(spec: dict, topic: str = "") -> dict:
    title = (spec.get("title") or topic or "New video").replace("\n", " ").strip()
    emojis = EMOJI.findall(title)
    words = [w for w in EMOJI.sub("", title).split() if not w.startswith("#")]
    title = " ".join(words[:8]) + (" " + emojis[0] if emojis else "")
    tags = [_tag(t) for t in (spec.get("hashtags") or []) if t and _tag(t) != "#"]
    tags = [t for t in dict.fromkeys(tags) if t.lower() != "#shorts"][:2] + ["#Shorts"]
    desc = (spec.get("description") or spec.get("caption") or "").strip()
    desc = re.sub(r"#\S+", "", desc).strip()
    return {"title": title, "description": desc, "hashtags": tags,
            "caption": f"{title}\n\n{desc}\n\n{' '.join(tags)}".replace("\n\n\n\n", "\n\n")}
