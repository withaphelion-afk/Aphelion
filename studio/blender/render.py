"""Blender entry point (run headless, never opened by hand):
  blender -b -P render.py -- --shot shot.json --quality draft --out frames/ [--check 6]
shot.json → scene built by the kit → PNG frames (or only N evenly spaced check frames)."""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import argparse
import bpy
import quality
import scenes

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ap = argparse.ArgumentParser()
ap.add_argument("--shot", required=True)
ap.add_argument("--quality", default="draft", choices=list(quality.PRESETS))
ap.add_argument("--out", required=True)
ap.add_argument("--check", type=int, default=0, help="render only N evenly spaced frames")
ap.add_argument("--blend", help="cache file: reuse the built scene across chunks (skips ~90 s rebuild)")
ap.add_argument("--range", help="lo-hi: render only this frame chunk (parallel workers)")
ap.add_argument("--engine", default=None, choices=[None, "EEVEE", "CYCLES"])
a = ap.parse_args(argv)

shot = json.load(open(a.shot))
t0 = time.time()
if a.blend and os.path.exists(a.blend):
    bpy.ops.wm.open_mainfile(filepath=a.blend)
else:
    scenes.build(shot)
    if a.blend:
        bpy.ops.wm.save_as_mainfile(filepath=a.blend, compress=True)
info = quality.apply(a.quality, a.engine or shot.get("engine"))  # shots needing refraction (x-ray/glass) set "engine": "CYCLES"
os.makedirs(a.out, exist_ok=True)
s = bpy.context.scene
frames = range(s.frame_start, s.frame_end + 1)
if a.range:
    lo, hi = map(int, a.range.split("-")); frames = range(max(lo, s.frame_start), min(hi, s.frame_end) + 1)
if a.check:
    n = a.check
    frames = sorted({s.frame_start + round(i * (s.frame_end - s.frame_start) / max(1, n - 1)) for i in range(n)})
print(f"BUILD {time.time() - t0:.1f}s · {info} · {len(frames)} frames", flush=True)
for f in frames:
    if a.range and os.path.exists(os.path.join(a.out, f"f{f:05d}.png")):
        continue  # resumable: a retried chunk skips finished frames
    t = time.time()
    s.frame_set(f)
    s.render.filepath = os.path.join(a.out, f"f{f:05d}.png")
    bpy.ops.render.render(write_still=True)
    print(f"FRAME {f} {time.time() - t:.1f}s", flush=True)
print(f"DONE {time.time() - t0:.1f}s", flush=True)
