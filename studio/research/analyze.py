"""Turn collected data into findings: buckets, outliers, timing, title/length patterns → data/report.md (+ optional Claude synthesis).

  python -m research.analyze            # stats report
  python -m research.analyze --claude   # plus Claude writes playbook rules from it (runs on your plan)
"""
from __future__ import annotations
import argparse, collections, json, re, statistics as stx
from datetime import datetime, timedelta, timezone
from pathlib import Path

DATA = Path(__file__).resolve().parent / "data"
IST = timezone(timedelta(hours=5, minutes=30))
BUCKETS = [(0, 1e5, "<100k"), (1e5, 1e6, "100k–1M"), (1e6, 1e7, "1M–10M"), (1e7, 1e8, "10M–100M"), (1e8, 1e13, "100M+")]


def load() -> list[dict]:
    latest = {}
    for line in (DATA / "videos.jsonl").read_text().splitlines():
        r = json.loads(line)
        latest[r["id"]] = r  # keep newest fetch
    return list(latest.values())


def bucket(v):
    return next(n for lo, hi, n in BUCKETS if lo <= v < hi)


def feats(r):
    t = r["title"]
    words = re.findall(r"\w+", t)
    return {
        "question": "?" in t, "number": bool(re.search(r"\d", t)), "emoji": bool(re.search(r"[\U0001F300-\U0001FAFF☀-➿]", t)),
        "hashtag": "#" in t, "caps_word": any(w.isupper() and len(w) > 2 for w in words), "what_if": "what if" in t.lower() or "क्या होगा" in t,
        "devanagari": bool(re.search(r"[ऀ-ॿ]", t)), "title_words": len(words),
    }


def med(xs):
    xs = [x for x in xs if x is not None]
    return round(stx.median(xs), 2) if xs else None


def pct(rows, k):
    return f"{100 * sum(feats(r)[k] for r in rows) / max(1, len(rows)):.0f}%"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--claude", action="store_true")
    a = ap.parse_args()
    rows = [r for r in load() if r["views"] > 0]
    by = collections.defaultdict(list)
    for r in rows:
        r["outlier"] = r["views"] / r["subs"] if r.get("subs") else None
        r["like_rate"] = 1000 * r["likes"] / r["views"] if r.get("likes") is not None else None
        r["comment_rate"] = 1000 * r["comments"] / r["views"] if r.get("comments") is not None else None
        by[bucket(r["views"])].append(r)
    L = [f"# Shorts research report ({len(rows)} videos, {datetime.now(IST):%Y-%m-%d})\n",
         "| bucket | n | median length s | median subs | median views/subs | likes per 1k | comments per 1k | question | number | emoji | #tag | 'what if' | Hindi script | median title words |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for _, _, n in BUCKETS:
        b = by.get(n, [])
        if not b:
            continue
        L.append(f"| {n} | {len(b)} | {med([r['duration_s'] for r in b])} | {med([r['subs'] for r in b])} | {med([r['outlier'] for r in b])} | "
                 f"{med([r['like_rate'] for r in b])} | {med([r['comment_rate'] for r in b])} | {pct(b,'question')} | {pct(b,'number')} | "
                 f"{pct(b,'emoji')} | {pct(b,'hashtag')} | {pct(b,'what_if')} | {pct(b,'devanagari')} | {med([feats(r)['title_words'] for r in b])} |")
    big = [r for r in rows if r["views"] >= 1e6]
    def when(rs, fmt):
        c = collections.Counter(datetime.fromisoformat(r["published_at"].replace("Z", "+00:00")).astimezone(IST).strftime(fmt) for r in rs)
        return ", ".join(f"{k}: {v}" for k, v in c.most_common(6))
    L += ["\n## When (1M+ videos, IST)", f"- Hour posted: {when(big, '%H:00')}", f"- Weekday: {when(big, '%a')}"]
    L += ["\n## Biggest outliers (views ÷ subscribers): the format won, not the audience"]
    for r in sorted([r for r in rows if r["outlier"]], key=lambda r: -r["outlier"])[:25]:
        L.append(f"- **{r['views']:,}** views · {r['subs']:,} subs · ×{r['outlier']:.0f} · {r['duration_s']}s · {r['channel']}: {r['title'][:90]} (youtube.com/shorts/{r['id']})")
    L += ["\n## Top 25 by views"]
    for r in sorted(rows, key=lambda r: -r["views"])[:25]:
        L.append(f"- **{r['views']:,}** · {r['duration_s']}s · {r['channel']} ({(r['subs'] or 0):,} subs): {r['title'][:90]}")
    kw = collections.defaultdict(list)
    for r in rows:
        for k in r["keywords"]:
            kw[k].append(r["views"])
    L += ["\n## Keyword demand (median views of top results)"] + [f"- {k}: {med(v):,.0f} (n={len(v)})" for k, v in sorted(kw.items(), key=lambda x: -(med(x[1]) or 0))]
    snaps = DATA / "snapshots.jsonl"
    if snaps.exists():
        L += ["\n## Growth (tracked videos)", "_see snapshots.jsonl; curves appear after a few days of tracking_"]
    report = "\n".join(L)
    (DATA / "report.md").write_text(report)
    print(report)
    if a.claude:
        import sys; sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
        from pipeline import llm
        sample = sorted(rows, key=lambda r: -(r["outlier"] or 0))[:80]
        rules = llm.ask("You analyse viral YouTube Shorts for a faceless channel. From this report and sample, write concrete, data-backed rules "
                        "(topics, title formulas, length, hooks, posting time) as markdown bullets citing numbers.\n\n" + report +
                        "\n\nSample (JSON):\n" + json.dumps([{k: r[k] for k in ("title", "views", "subs", "duration_s", "channel", "keywords")} for r in sample], ensure_ascii=False))
        (DATA / "claude_findings.md").write_text(rules)
        print("\n✔ Claude findings → data/claude_findings.md")


if __name__ == "__main__":
    main()
