"""Growth tracking ("when"): snapshot views of recent Shorts repeatedly to learn how winners take off.

  python -m research.track --discover   # find new Shorts (<48h) in our niches and add them to the watchlist
  python -m research.track              # snapshot every watched video (cheap: 1 unit / 50 videos)
Run every 6h (cron / GitHub Actions). Data: data/watch.json, data/snapshots.jsonl
"""
from __future__ import annotations
import argparse, datetime as dt, json
from pathlib import Path
from .yt import YT
from .collect import KEYWORDS

DATA = Path(__file__).resolve().parent / "data"
WATCH = DATA / "watch.json"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--discover", action="store_true")
    ap.add_argument("--max-age-days", type=int, default=14, help="stop tracking after this age")
    a = ap.parse_args()
    DATA.mkdir(exist_ok=True)
    yt, now = YT(), dt.datetime.now(dt.timezone.utc)
    watch = json.loads(WATCH.read_text()) if WATCH.exists() else {}
    if a.discover:
        after = (now - dt.timedelta(hours=48)).strftime("%Y-%m-%dT%H:%M:%SZ")
        for lang, kws in KEYWORDS.items():
            for kw in kws:
                for vid in yt.search_shorts(kw, after, lang=lang):  # top by views among <48h-old
                    watch.setdefault(vid, {"kw": kw, "lang": lang})
    alive = {}
    with (DATA / "snapshots.jsonl").open("a") as f:
        for v in yt.videos(list(watch)):
            pub = dt.datetime.fromisoformat(v["snippet"]["publishedAt"].replace("Z", "+00:00"))
            age_h = (now - pub).total_seconds() / 3600
            st = v.get("statistics", {})
            f.write(json.dumps({"id": v["id"], "t": now.isoformat(), "age_h": round(age_h, 1), "views": int(st.get("viewCount", 0)),
                                "likes": int(st.get("likeCount", 0)) if "likeCount" in st else None,
                                "comments": int(st.get("commentCount", 0)) if "commentCount" in st else None}) + "\n")
            if age_h < a.max_age_days * 24:
                alive[v["id"]] = watch[v["id"]]
    WATCH.write_text(json.dumps(alive))
    print(f"✔ snapshot of {len(alive)} videos (quota {yt.used})")


if __name__ == "__main__":
    main()
