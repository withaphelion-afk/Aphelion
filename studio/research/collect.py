"""Sweep: search Shorts per keyword × time window, enrich with stats + channel size, append to data/.

  python -m research.collect                       # default niches, EN + HI
  python -m research.collect --keywords "what if" "space facts" --windows 7 30
Quota: each keyword×window = 100 units (search) + ~2 units (details). Default ≈ 4,800 units.
"""
from __future__ import annotations
import argparse, datetime as dt, json
from pathlib import Path
from .yt import YT, seconds

DATA = Path(__file__).resolve().parent / "data"
KEYWORDS = {
    "en": ["what if", "what would happen if", "space facts", "universe facts", "history facts", "science facts",
           "psychology facts", "money facts", "did you know facts", "earth facts"],
    "hi": ["क्या होगा अगर", "रोचक तथ्य", "अंतरिक्ष तथ्य", "इतिहास तथ्य", "amazing facts in hindi", "what if hindi"],
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--keywords", nargs="*")
    ap.add_argument("--lang", choices=["en", "hi", "both"], default="both")
    ap.add_argument("--windows", nargs="*", type=int, default=[7, 30, 365], help="days back")
    ap.add_argument("--budget", type=int, default=9000)
    a = ap.parse_args()
    yt, now = YT(a.budget), dt.datetime.now(dt.timezone.utc)
    jobs = [(k, l) for l in (["en", "hi"] if a.lang == "both" else [a.lang]) for k in (a.keywords or KEYWORDS[l])]
    found: dict[str, dict] = {}
    for kw, lang in jobs:
        for days in a.windows:
            after = (now - dt.timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")
            try:
                for vid in yt.search_shorts(kw, after, lang=lang):
                    found.setdefault(vid, {"keywords": set(), "windows": set(), "lang": lang})
                    found[vid]["keywords"].add(kw); found[vid]["windows"].add(days)
            except RuntimeError as e:
                print("stop:", e); break
        print(f"{kw!r:30} total ids {len(found):5}  quota {yt.used}")
    vids = yt.videos(list(found))
    vids = [v for v in vids if seconds(v["contentDetails"].get("duration")) <= 180]
    chans = yt.channels(list({v["snippet"]["channelId"] for v in vids}))
    DATA.mkdir(exist_ok=True)
    out = DATA / "videos.jsonl"
    with out.open("a") as f:
        for v in vids:
            s, st, c = v["snippet"], v.get("statistics", {}), chans.get(v["snippet"]["channelId"], {})
            cs = c.get("statistics", {})
            rec = {
                "id": v["id"], "fetched_at": now.isoformat(), "published_at": s["publishedAt"],
                "title": s["title"], "description": s.get("description", "")[:500], "tags": s.get("tags", [])[:30],
                "channel_id": s["channelId"], "channel": s["channelTitle"], "lang_hint": found[v["id"]]["lang"],
                "default_lang": s.get("defaultAudioLanguage") or s.get("defaultLanguage"),
                "keywords": sorted(found[v["id"]]["keywords"]), "duration_s": seconds(v["contentDetails"]["duration"]),
                "views": int(st.get("viewCount", 0)), "likes": int(st.get("likeCount", 0)) if "likeCount" in st else None,
                "comments": int(st.get("commentCount", 0)) if "commentCount" in st else None,
                "subs": int(cs["subscriberCount"]) if cs.get("subscriberCount") else None,
                "channel_videos": int(cs.get("videoCount", 0)), "channel_created": c.get("snippet", {}).get("publishedAt"),
                "thumb": s.get("thumbnails", {}).get("high", {}).get("url"),
            }
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print(f"✔ {len(vids)} shorts → {out}  (quota used {yt.used})")


if __name__ == "__main__":
    main()
