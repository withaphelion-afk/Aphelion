"""Shot list (Claude) → realistic 3D Short.  Claude writes ~1 KB of JSON; everything else is code.

  python -m pipeline.film "What if you swallowed gum?"        # Claude writes the shot list
  python -m pipeline.film --spec data/films/x.json [--quality preview|final] [--feedback "..."]
Steps: validate → voice per shot → shot timing = voice → Blender per shot (cached by content hash,
so a redo only re-renders changed shots) → concat → captions (word-timed, calm) → foley + music mix → MP4 + post meta."""
from __future__ import annotations
import argparse, hashlib, json, shutil, subprocess, time
from pathlib import Path
import numpy as np
import soundfile as sf

from . import llm, blender as B
from .make import mix, pick_music, PLAYBOOK

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / ".cache" / "shots"
KIT = dict(scene={"studio", "xray", "outdoor", "space", "versus"}, look={"ari", "mira"},
           action={"walk", "run", "jump", "jump_crouch", "fall", "wave", "shrug", "hands_head", "hand_mouth", "gesture", "bend", "idle_talk"},
           expr={"neutral", "smile", "big_smile", "shocked", "worried", "thinking", "disgust", "pain", "smirk"},
           frame={"wide", "full", "medium", "closeup", "macro"},
           move={"static", "push_in", "pull_out", "orbit", "rise", "crash_zoom", "handheld"})


def log(m, t0=[time.time()]):
    print(f"[{time.time() - t0[0]:6.1f}s] {m}", flush=True)


def validate(spec: dict) -> dict:
    """Drop anything outside the kit instead of failing: Claude's mistakes never break a render."""
    shots = []
    for s in spec.get("shots", [])[:14]:
        sc = s.get("scene") if s.get("scene") in KIT["scene"] else "studio"
        chars = []
        for c in (s.get("characters") or [{"look": "ari"}])[:2]:
            perf = [[p[0], float(min(max(p[1], 0.5), 6)), (p[2] if len(p) > 2 and p[2] in KIT["expr"] else "neutral")]
                    for p in c.get("perform", []) if isinstance(p, list) and p and p[0] in KIT["action"]] or [["idle_talk", 2.0, "neutral"]]
            chars.append({"look": c.get("look") if c.get("look") in KIT["look"] else "ari", "perform": perf})
        cam = s.get("camera") or {}
        cam = {"frame": cam.get("frame") if cam.get("frame") in KIT["frame"] else "full",
               "move": cam.get("move") if cam.get("move") in KIT["move"] else "push_in",
               "angle": max(-60, min(60, float(cam.get("angle", 0)))), "tilt": max(-10, min(40, float(cam.get("tilt", 6))))}
        out = {"say": str(s.get("say", "")).strip(), "scene": sc, "characters": chars, "camera": cam,
               "sfx": [x for x in s.get("sfx", []) if isinstance(x, dict) and "sfx" in x], "label": str(s.get("label", ""))[:28]}
        for k in ("time", "ground"):
            if k in s:
                out[k] = s[k]
        shots.append(out)
    if not shots:
        raise ValueError("shot list has no shots")
    spec["shots"] = shots
    return spec


def fit(shot: dict, secs: float):
    """Stretch/trim each character's action plan so the shot lasts exactly `secs` (voice-led timing)."""
    for c in shot["characters"]:
        tot = sum(p[1] for p in c["perform"])
        k = secs / tot
        if 0.75 <= k <= 1.35:
            for p in c["perform"]:
                p[1] = round(p[1] * k, 3)
        elif k > 1.35:
            c["perform"].append(["idle_talk", round(secs - tot, 3), c["perform"][-1][2]])
        else:
            acc, keep = 0.0, []
            for p in c["perform"]:
                take = min(p[1], secs - acc)
                if take > 0.2:
                    keep.append([p[0], round(take, 3), p[2]]); acc += take
            c["perform"] = keep or [["idle_talk", secs, "neutral"]]
    shot["duration"] = round(secs, 3)


def shot_key(shot, quality):
    blob = json.dumps({k: v for k, v in shot.items() if k not in ("say", "label", "sfx")}, sort_keys=True) + quality
    kit = "".join(sorted(p.read_text() for p in (ROOT / "blender").glob("*.py")))  # kit changes invalidate the cache
    return hashlib.sha1((blob + kit).encode()).hexdigest()[:16]


def render_shot(shot, quality) -> Path:
    key = shot_key(shot, quality); clip = CACHE / f"{key}.mp4"
    if clip.exists():
        return clip
    CACHE.mkdir(parents=True, exist_ok=True)
    js = CACHE / f"{key}.json"; js.write_text(json.dumps(shot))
    out = B.out_dir(js)
    made = B.render(js, out, quality)
    shutil.copy(made, clip); shutil.rmtree(out, ignore_errors=True)
    return clip


def voice_for(shots, run: Path, voice: str):
    from voice import voice as V
    clips, t = [], 0.0
    for i, s in enumerate(shots):
        a = V.speak(s["say"], voice) if s["say"] else np.zeros(int(0.8 * V.SR), np.float32)
        secs = max(1.6, len(a) / V.SR + 0.35)
        pad = np.zeros(int(secs * V.SR) - len(a), np.float32)
        clips.append(np.concatenate([a, pad])); s["_t0"] = t; t += secs
        fit(s, secs)
    sf.write(run / "voice.wav", np.concatenate(clips), V.SR)
    return t, V.SR


def foley(shots, total, sr, run: Path):
    try:
        from audio import cues as C
    except ImportError:
        sf.write(run / "sfx.wav", np.zeros(int(total * sr), np.float32), sr); return
    allc = []
    for i, s in enumerate(shots):
        t0 = s["_t0"]
        for c in s["characters"]:
            allc += C.cues_for_perform(c["perform"], t0)
        allc += [{**x, "t": t0 + float(x.get("t", 0))} for x in s["sfx"]]
        if i:  # every cut gets a soft transition whoosh
            allc.append({"t": max(0, t0 - 0.12), "sfx": "whoosh_slow", "gain": -9})
    sf.write(run / "sfx.wav", C.cue_track(allc, total, sr), sr)


def captions(run: Path, shots) -> Path:
    """Calm lowercase captions, 2–4 words per line, word-timed (whisper), centred lower third. ASS for crisp text."""
    from voice import voice as V
    words = V.words(run / "voice.wav")
    lines, cur = [], []
    for w in words:
        cur.append(w)
        if len(cur) >= 4 or w["word"].rstrip().endswith((".", "?", "!", ",")):
            lines.append(cur); cur = []
    if cur:
        lines.append(cur)
    ts = lambda s: f"{int(s // 3600)}:{int(s % 3600 // 60):02d}:{s % 60:05.2f}"
    head = ("[Script Info]\nScriptType: v4.00+\nPlayResX: 1080\nPlayResY: 1920\n\n[V4+ Styles]\n"
            "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
            "Style: Cap,DejaVu Sans,74,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,1,0,0,0,100,100,0,0,1,4,2,2,80,80,560,1\n"
            "Style: Tag,DejaVu Sans,52,&H0000D7FF,&H00FFFFFF,&H00000000,&H96000000,1,0,0,0,100,100,1,0,3,10,0,8,80,80,260,1\n\n"
            "[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n")
    ev = []
    for ln in lines:
        a, b = ln[0]["start"], ln[-1]["end"] + 0.12
        text = " ".join(w["word"].strip() for w in ln).lower()
        ev.append(f"Dialogue: 0,{ts(a)},{ts(b)},Cap,,0,0,0,,{{\\fad(60,60)}}{text}")
    for s in shots:
        if s["label"]:
            ev.append(f"Dialogue: 1,{ts(s['_t0'] + 0.15)},{ts(s['_t0'] + s['duration'] - 0.1)},Tag,,0,0,0,,{{\\fad(120,120)}}{s['label'].upper()}")
    p = run / "captions.ass"; p.write_text(head + "\n".join(ev) + "\n")
    return p


def produce(spec: dict, quality="preview", voice="narrator", music=None, run: Path | None = None) -> Path:
    spec = validate(spec)
    run = run or ROOT / "runs" / f"film-{time.strftime('%Y%m%d-%H%M%S')}"; run.mkdir(parents=True, exist_ok=True)
    total, sr = voice_for(spec["shots"], run, voice); log(f"voice {total:.1f}s")
    clips = []
    for i, s in enumerate(spec["shots"]):
        clips.append(render_shot({k: v for k, v in s.items() if not k.startswith("_")}, quality)); log(f"shot {i + 1}/{len(spec['shots'])}")
    (run / "clips.txt").write_text("".join(f"file '{c}'\n" for c in clips))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(run / "clips.txt"), "-c", "copy", str(run / "picture.mp4")], check=True)
    foley(spec["shots"], total, sr, run); mix(run, run / "audio.wav", pick_music(music))
    cap = captions(run, spec["shots"])
    out = run / "video.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(run / "picture.mp4"), "-i", str(run / "audio.wav"),
                    "-vf", f"scale=1080:1920:flags=lanczos,ass={cap}", "-c:v", "libx264", "-preset", "slow", "-crf", "16",
                    "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(out)], check=True)
    meta = {k: spec.get(k) for k in ("title", "hook", "description", "hashtags")}
    (run / "meta.json").write_text(json.dumps(meta, indent=1)); (run / "spec.json").write_text(json.dumps(spec, indent=1))
    log(f"done → {out}")
    return out


def write(topic, feedback=""):
    pb = PLAYBOOK.read_text() if PLAYBOOK.exists() else "(none yet)"
    return llm.ask_json(llm.render_prompt("film", topic=topic, playbook=pb, feedback=feedback or "(none)"))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("topic", nargs="?"); ap.add_argument("--spec")
    ap.add_argument("--quality", default="preview", choices=["draft", "preview", "final"]); ap.add_argument("--feedback", default="")
    ap.add_argument("--voice", default="narrator"); ap.add_argument("--music"); a = ap.parse_args()
    spec = json.loads(Path(a.spec).read_text()) if a.spec else write(a.topic, a.feedback)
    print(produce(spec, a.quality, a.voice, a.music))


if __name__ == "__main__":
    main()
