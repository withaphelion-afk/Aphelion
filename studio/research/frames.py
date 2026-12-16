"""Contact sheets of viral Shorts: per video, YouTube's 4 preview frames (thumb, 25%, 50%, 75%).
Cheap visual design research: one image covers 8 videos.  Usage:
  python -m research.frames --set top|outliers --n 24
Output: research/data/sheets/<set>_<k>.jpg"""
import argparse, io, json, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from PIL import Image, ImageDraw

D = Path(__file__).parent / "data"
FR = ["hq1", "hq2", "hq3", "hqdefault"]  # 25/50/75% + thumbnail


def load():
    seen = {}
    for l in open(D / "videos.jsonl"):
        x = json.loads(l); seen.setdefault(x["id"], x)
    v = list(seen.values())
    for x in v:
        x["o"] = x["views"] / max(x.get("subs") or 1, 1)
    return v


def pick(v, s, n):
    if s == "top":
        return sorted([x for x in v if x["views"] >= 1e6], key=lambda x: -x["views"])[:n]
    return sorted([x for x in v if x["views"] >= 3e5 and x["o"] > 300], key=lambda x: -x["o"])[:n]


def grab(vid, f):
    try:
        b = urllib.request.urlopen(f"https://i.ytimg.com/vi/{vid}/{f}.jpg", timeout=15).read()
        im = Image.open(io.BytesIO(b)).convert("RGB")
        w, h = im.size  # 4:3 letterboxed; crop centre 9:16 strip
        cw = int(h * 9 / 16)
        return im.crop(((w - cw) // 2, 0, (w + cw) // 2, h)).resize((180, 320))
    except Exception:
        return Image.new("RGB", (180, 320), (40, 40, 40))


def main():
    a = argparse.ArgumentParser(); a.add_argument("--set", default="top"); a.add_argument("--n", type=int, default=24)
    a.add_argument("--per", type=int, default=6)
    a = a.parse_args()
    vids = pick(load(), a.set, a.n)
    out = D / "sheets"; out.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(16) as ex:
        frames = list(ex.map(lambda t: grab(*t), [(x["id"], f) for x in vids for f in FR]))
    for k in range(0, len(vids), a.per):
        chunk = vids[k:k + a.per]
        sheet = Image.new("RGB", (4 * 180 + 260, len(chunk) * 330), (0, 0, 0))
        d = ImageDraw.Draw(sheet)
        for i, x in enumerate(chunk):
            for j in range(4):
                sheet.paste(frames[(k + i) * 4 + j], (j * 180, i * 330))
            t = f"#{k+i+1} {x['views']/1e6:.1f}M\n{x['duration_s']}s x{x['o']:.0f}\n{x['channel'][:22]}\n" + "\n".join(
                x["title"][m:m + 30] for m in range(0, min(len(x["title"]), 120), 30))
            d.text((4 * 180 + 8, i * 330 + 8), t, fill=(255, 255, 255))
        p = out / f"{a.set}_{k // a.per + 1}.jpg"; sheet.save(p, quality=80); print(p)


if __name__ == "__main__":
    main()
