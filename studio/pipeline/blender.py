"""Run the Blender kit headless from Python (the owner never opens Blender).

  python -m pipeline.blender shot.json --quality draft          → runs/3d/<name>/frames + clip.mp4
  python -m pipeline.blender shot.json --check 6                → only 6 frames + check.jpg contact sheet
Blender binary: $BLENDER, else `blender` on PATH (snap: /snap/bin/blender)."""
from __future__ import annotations
import argparse, os, shutil, subprocess, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KIT = ROOT / "blender"


def binary() -> str:
    for c in (os.environ.get("BLENDER"), shutil.which("blender"), "/snap/bin/blender"):
        if c and Path(c).exists():
            return c
    sys.exit("Blender not found: install it (sudo snap install blender --classic) or set BLENDER=/path/to/blender")


def out_dir(shot) -> Path:
    d = ROOT / "runs" / "3d" / Path(shot).stem; d.mkdir(parents=True, exist_ok=True); return d


def render(shot: Path, out: Path, quality="draft", check=0, engine=None, fps=30, frame_range=None) -> Path:
    frames = out / ("check" if check else f"frames_{quality}")
    if not frame_range:
        shutil.rmtree(frames, ignore_errors=True)
    # no --factory-startup: the MPFB extension (character builder) must load
    cmd = [binary(), "-b", "-noaudio", "-P", str(KIT / "render.py"), "--",
           "--shot", str(shot), "--quality", quality, "--out", str(frames)]
    if check:
        cmd += ["--check", str(check)]
    if engine:
        cmd += ["--engine", engine]
    bl = out / "scene.blend"
    if bl.exists() and bl.stat().st_mtime < max(Path(shot).stat().st_mtime, max(p.stat().st_mtime for p in KIT.glob("*.py"))):
        bl.unlink()  # shot or kit changed → rebuild
    if frame_range:
        cmd += ["--range", f"{frame_range[0]}-{frame_range[1]}", "--blend", str(out / "scene.blend")]
    t = time.time()
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    log = []
    for line in p.stdout:
        log.append(line)
        if line.startswith(("BUILD", "FRAME", "DONE", "Traceback")) or "Error" in line:
            print("  " + line.rstrip(), flush=True)
    if p.wait() != 0 or not any(l.startswith("DONE") for l in log):
        (out / "blender.log").write_text("".join(log))
        raise RuntimeError(f"Blender failed, see {out / 'blender.log'}")
    print(f"  blender {time.time() - t:.0f}s", flush=True)
    if frame_range:
        return frames
    if check:
        return sheet(sorted(frames.glob("*.png")), out / "check.jpg")
    clip = out / f"clip_{quality}.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(fps), "-pattern_type", "glob", "-i", str(frames / "*.png"),
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-vf", "scale=trunc(iw/2)*2:trunc(ih/2)*2", str(clip)], check=True)
    return clip


def sheet(pngs: list[Path], out: Path) -> Path:
    """Frame check: all sampled frames side by side in one image (cheap to review)."""
    from PIL import Image
    ims = [Image.open(p).convert("RGB") for p in pngs]
    h = 640; ims = [im.resize((int(im.width * h / im.height), h)) for im in ims]
    s = Image.new("RGB", (sum(i.width for i in ims) + 8 * (len(ims) - 1), h), (0, 0, 0))
    x = 0
    for im in ims:
        s.paste(im, (x, 0)); x += im.width + 8
    s.save(out, quality=85)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("shot")
    ap.add_argument("--quality", default="draft", choices=["draft", "preview", "final", "final4k"])
    ap.add_argument("--check", type=int, default=0)
    ap.add_argument("--engine", choices=["EEVEE", "CYCLES"])
    a = ap.parse_args()
    shot = Path(a.shot).resolve()
    out = ROOT / "runs" / "3d" / shot.stem
    out.mkdir(parents=True, exist_ok=True)
    print(f"✔ {render(shot, out, a.quality, a.check, a.engine)}")


if __name__ == "__main__":
    main()
