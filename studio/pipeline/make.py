"""One command: topic → script (Claude) → voice → SFX/music mix → captions → rendered MP4.

  python -m pipeline.make "why we forget dreams"
  python -m pipeline.make --spec data/demo.json --preview
Output: runs/<id>/{spec.json, meta.json, audio.wav, video.mp4}
"""
from __future__ import annotations
import argparse, hashlib, json, os, random, re, shutil, subprocess, time
from pathlib import Path
import numpy as np
import soundfile as sf

from voice import voice as V
from . import images, llm, meta, sfx, timeline

ROOT = Path(__file__).resolve().parent.parent
VIDEO = ROOT / "video"
THEMES = json.loads((ROOT / "pipeline" / "themes.json").read_text())
PLAYBOOK = ROOT / "playbook" / "playbook.md"
FPS, TRANSITION = 60, 14


def log(msg: str, t0=[time.time()]):
    print(f"[{time.time() - t0[0]:6.1f}s] {msg}", flush=True)


def write_script(topic: str, feedback: str = "") -> dict:
    pb = PLAYBOOK.read_text() if PLAYBOOK.exists() else "(none yet)"
    return llm.ask_json(llm.render_prompt("script", topic=topic, playbook=pb, feedback=feedback or "(none)"))


def scene_text(s: dict) -> str:
    """Fallback narration when a scene has no `say`."""
    for k in ("say", "text", "word"):
        if s.get(k):
            return s[k]
    if s["type"] == "kinetic":
        return " ".join(s["lines"])
    if s["type"] == "list":
        return s["title"] + ". " + ". ".join(s["items"])
    if s["type"] == "stat":
        return f'{s.get("prefix","")}{s["value"]}{s.get("suffix","")} {s["label"]}'
    return ""


def place(track: np.ndarray, clip: np.ndarray, at_s: float, gain: float = 1.0):
    i = int(at_s * V.SR)
    if i >= len(track):
        return
    n = min(len(clip), len(track) - i)
    track[i:i + n] += clip[:n] * gain


def build_audio(spec: dict, run: Path, voice: str) -> list[dict]:
    T = spec["transition"] / spec["fps"]
    clips = []
    for i, s in enumerate(spec["scenes"]):
        clips.append(V.speak(scene_text(s), voice))
        # scene must hold: half the incoming transition + speech + tail + the outgoing transition
        s["duration"] = round(len(clips[-1]) / V.SR + 1.5 * T + 0.18, 3)
        log(f"voice {i + 1}/{len(spec['scenes'])} {s['type']:8s} {s['duration']:.2f}s")
    durs, starts, total = timeline.frames(spec["fps"], spec["transition"], [s["duration"] for s in spec["scenes"]])
    n = int(total / spec["fps"] * V.SR) + V.SR
    vox, fx = np.zeros(n, np.float32), np.zeros(n, np.float32)
    kit = {k: sf.read(p, dtype="float32")[0] for k, p in sfx.ensure().items()}
    for i, (c, st) in enumerate(zip(clips, starts)):
        t = st / spec["fps"]
        place(vox, c, t + (T * 0.5 if i else 0.05))
        if i:
            place(fx, kit["whoosh"], max(0, t - 0.1), 0.5)
        typ = spec["scenes"][i]["type"]
        if typ in ("hook", "bigword", "stat", "bigstat"):
            place(fx, kit["boom"], t + (0.15 if typ == "hook" else 0.08), 0.6)
        if typ == "outro":
            place(fx, kit["riser"], max(0, t - 1.0), 0.35)
    sf.write(run / "voice.wav", vox, V.SR)
    sf.write(run / "sfx.wav", fx, V.SR)
    return V.words(run / "voice.wav")


def mix(run: Path, out: Path, music: Path | None):
    """Broadcast-style chain: cleaned voice on top, SFX under it, music ducked by the voice, -14 LUFS."""
    inputs = ["-i", str(run / "voice.wav"), "-i", str(run / "sfx.wav")]
    vchain = "[0]highpass=f=80,equalizer=f=3200:t=q:w=1.2:g=3,acompressor=threshold=-20dB:ratio=3:attack=5:release=80,asplit=2[v][key]"
    if music:
        inputs += ["-stream_loop", "-1", "-i", str(music)]
        graph = (f"{vchain};[2]volume=0.22,aresample=24000[m];[m][key]sidechaincompress=threshold=0.03:ratio=8:attack=20:release=300[md];"
                 "[1]volume=0.8[fx];[v][fx][md]amix=inputs=3:duration=first:normalize=0,loudnorm=I=-14:TP=-1.0:LRA=9[out]")
    else:
        graph = f"{vchain};[key]anullsink;[1]volume=0.8[fx];[v][fx]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-14:TP=-1.0:LRA=9[out]"
    subprocess.run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", graph, "-map", "[out]", "-ar", "48000", "-ac", "2", str(out)], check=True)


def pick_music(arg: str | None) -> Path | None:
    if arg:
        return Path(arg)
    tracks = [p for p in (ROOT / "assets" / "music").glob("*") if p.suffix.lower() in (".mp3", ".wav", ".m4a", ".ogg")]
    return random.choice(tracks) if tracks else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("topic", nargs="?")
    ap.add_argument("--pick", type=int, help="use topic N from the latest `python -m pipeline.scout` run")
    ap.add_argument("--spec", help="use an existing spec JSON instead of asking Claude")
    ap.add_argument("--voice", help="preset (narrator, energetic, female, calm, hindi_m, hindi_f) or Kokoro id")
    ap.add_argument("--music", help="music file (default: random from assets/music)")
    ap.add_argument("--preview", action="store_true", help="half-res 30fps fast render")
    ap.add_argument("--no-render", action="store_true")
    a = ap.parse_args()
    if a.pick:
        latest = sorted((ROOT / "runs").glob("topics-*.json"))[-1]
        t = json.loads(latest.read_text())["topics"][a.pick - 1]
        a.topic = f'{t["topic"]}. Hook idea: {t.get("hook", "")}. Angle: {t.get("angle", "")}'
    if not (a.topic or a.spec):
        ap.error("give a topic or --spec")

    spec = json.loads(Path(a.spec).read_text()) if a.spec else None
    produce(a.topic, spec=spec, voice=a.voice, music=a.music, preview=a.preview, render=not a.no_render,
            key=a.topic or (spec or {}).get("title") or Path(a.spec or "video").stem)


def produce(topic: str | None, spec: dict | None = None, feedback: str = "", voice: str | None = None,
            music: str | None = None, preview: bool = False, render: bool = True, key: str | None = None) -> Path:
    """Topic (or ready spec) → runs/<id>/ with video.mp4. Reused by the CLI and the worker."""
    if spec is None:
        log(f"writing script: {topic}")
        spec = write_script(topic, feedback)
    key = key or topic or spec.get("title") or "video"
    rid = time.strftime("%Y%m%d-%H%M%S") + "-" + re.sub(r"[^a-z0-9]+", "-", key.lower())[:40].strip("-")
    run = ROOT / "runs" / rid
    run.mkdir(parents=True)
    spec.setdefault("fps", FPS)
    spec.setdefault("transition", TRANSITION)
    spec.setdefault("theme", THEMES[int(hashlib.md5(key.encode()).hexdigest(), 16) % len(THEMES)])
    voice = voice or spec.get("voice") or "narrator"

    pub = VIDEO / "public" / "runs" / rid
    pub.mkdir(parents=True, exist_ok=True)
    for i, s in enumerate(spec["scenes"]):  # pictures (cached; paced for the free tier)
        if s.get("img"):
            first = next(j for j, x in enumerate(spec["scenes"]) if x.get("img") == s["img"])  # same prompt = same picture (loop ending)
            p = images.fetch(s["img"], seed=7 + first)
            if p:
                shutil.copy(p, pub / f"img{i}.jpg"); shutil.copy(p, run / f"img{i}.jpg")
                s["bg"] = f"runs/{rid}/img{i}.jpg"
            log(f"image {i + 1}/{len(spec['scenes'])} {'ok' if p else 'MISSING (gradient fallback)'}")
    spec["captions"] = build_audio(spec, run, voice)
    log(f"captions: {len(spec['captions'])} words")
    mix(run, pub / "audio.wav", pick_music(music))
    shutil.copy(pub / "audio.wav", run / "audio.wav")
    spec["audio"] = f"runs/{rid}/audio.wav"
    (run / "spec.json").write_text(json.dumps(spec, indent=1))
    m = meta.build(spec, topic or "")
    spec["title"], spec["caption"] = m["title"], m["caption"]
    (run / "spec.json").write_text(json.dumps(spec, indent=1))
    (run / "meta.json").write_text(json.dumps(m | {"voice": voice, "id": rid}, indent=1, ensure_ascii=False))
    log("audio mixed")
    if render:
        env = os.environ | ({"PREVIEW": "1"} if preview else {})
        subprocess.run(["node", "render.mjs", str(run / "spec.json"), str(run / "video.mp4")], cwd=VIDEO, env=env, check=True)
        shutil.rmtree(pub, ignore_errors=True)  # audio is baked into the mp4 now
        log(f"✔ {run / 'video.mp4'}")
    return run


if __name__ == "__main__":
    main()
