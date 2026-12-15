"""Trend scout: free sources → Claude ranks for virality → runs/topics-<date>.json

  python -m pipeline.scout                 # default niches
  python -m pipeline.scout --geo IN --top 8
Sources need no keys: Google Trends daily RSS, Reddit top-of-day JSON, Wikipedia most-read.
"""
from __future__ import annotations
import argparse, datetime as dt, json, re, time, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from xml.etree import ElementTree as ET
from . import llm

ROOT = Path(__file__).resolve().parent.parent
UA = {"User-Agent": "aphelion-studio/0.1 (trend scout)"}
SUBREDDITS = ["todayilearned", "interestingasfuck", "science", "space", "Damnthatsinteresting", "explainlikeimfive", "technology", "history"]


def _get(url: str, timeout=15, tries=3) -> bytes:
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code != 429 or k == tries - 1:
                raise
            time.sleep(2 * (k + 1))


def google_trends(geo: str) -> list[dict]:
    root = ET.fromstring(_get(f"https://trends.google.com/trending/rss?geo={geo}"))
    ns = {"ht": "https://trends.google.com/trending/rss"}
    out = []
    for it in root.iter("item"):
        news = it.find("ht:news_item/ht:news_item_title", ns)
        out.append({"src": f"google-trends:{geo}", "title": it.findtext("title"), "signal": it.findtext("ht:approx_traffic", "", ns),
                    "context": news.text if news is not None else ""})
    return out


def reddit(sub: str) -> list[dict]:
    d = json.loads(_get(f"https://www.reddit.com/r/{sub}/top.json?t=day&limit=8"))
    return [{"src": f"reddit:{sub}", "title": c["data"]["title"], "signal": f'{c["data"]["ups"]} upvotes'} for c in d["data"]["children"]]


def wikipedia() -> list[dict]:
    day = dt.date.today() - dt.timedelta(days=1)
    d = json.loads(_get(f"https://en.wikipedia.org/api/rest_v1/feed/featured/{day:%Y/%m/%d}"))
    return [{"src": "wikipedia-mostread", "title": a["normalizedtitle"], "signal": f'{a.get("views", 0)} views', "context": a.get("description", "")}
            for a in d.get("mostread", {}).get("articles", [])[:15]]


def hackernews(n: int = 15) -> list[dict]:
    ids = json.loads(_get("https://hacker-news.firebaseio.com/v0/topstories.json"))[:n]
    with ThreadPoolExecutor(8) as ex:
        items = list(ex.map(lambda i: json.loads(_get(f"https://hacker-news.firebaseio.com/v0/item/{i}.json")), ids))
    return [{"src": "hackernews", "title": it.get("title", ""), "signal": f'{it.get("score", 0)} points'} for it in items if it]


def collect(geo: str) -> list[dict]:
    jobs = [lambda: google_trends(geo), wikipedia, hackernews] + [lambda s=s: reddit(s) for s in SUBREDDITS]
    items = []
    with ThreadPoolExecutor(8) as ex:
        for f in [ex.submit(j) for j in jobs]:
            try:
                items += f.result()
            except Exception as e:  # one dead source must not kill the run
                print("source failed:", e)
    seen, uniq = set(), []
    for i in items:
        k = re.sub(r"\W+", "", (i["title"] or "").lower())[:60]
        if k and k not in seen:
            seen.add(k); uniq.append(i)
    return uniq


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--geo", default="IN")
    ap.add_argument("--niche", default="mind-blowing science, psychology, history, tech and space facts")
    ap.add_argument("--top", type=int, default=6)
    ap.add_argument("--raw", action="store_true", help="only collect, don't rank")
    ap.add_argument("--push", action="store_true", help="send ranked topics to Aphelion for approval")
    a = ap.parse_args()
    items = collect(a.geo)
    print(f"collected {len(items)} signals")
    out = ROOT / "runs" / f"topics-{dt.date.today()}.json"
    if a.raw:
        out.write_text(json.dumps(items, indent=1)); print(out); return
    pb = (ROOT / "playbook" / "playbook.md")
    ranked = llm.ask_json(llm.render_prompt("rank", niche=a.niche, top=str(a.top), signals=items,
                                            playbook=pb.read_text() if pb.exists() else "(none yet)"))
    out.write_text(json.dumps(ranked, indent=1))
    for i, t in enumerate(ranked.get("topics", []), 1):
        print(f"{i}. [{t.get('score')}] {t.get('topic')} — {t.get('hook')}")
    print(out)
    if a.push:
        from . import aphelion
        made = aphelion.post("/api/studio/topics", {"topics": ranked.get("topics", [])})["created"]
        print(f"→ {len(made)} new topics waiting for approval in Aphelion /studio")


if __name__ == "__main__":
    main()
