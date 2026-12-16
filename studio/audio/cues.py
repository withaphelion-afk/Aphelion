"""Frame-accurate foley cue track.

cue_track([{"t": 1.20, "sfx": "footstep", "gain": -2}], total_s=30, sr=24000) -> mono float32
  - variants picked round-robin per tag, light random pitch (+-3%) and gain (+-1.5 dB)
  - "gain" (dB, optional) is added on top of the tag's default mix level (LEVEL_DB)
cues_for_perform([["walk", 2.4, "neutral"], ["jump", 1.5, "shocked"]], start_s=3.0) -> cues
Self-test: python3 -m audio.cues --demo   (from studio/)
"""
from __future__ import annotations
import argparse, functools, json
import numpy as np
import soundfile as sf
from scipy import signal

from . import foley

# Default mix level per tag (dB relative to the -3 dBFS source files). Beds sit well under the voice.
LEVEL_DB = {
    "room_tone": -24, "wind_ambience": -16, "rumble_low": -8, "crowd_gasp": -10, "heartbeat": -4,
    "breath_in": -8, "breath_out": -8, "swish_cloth": -9, "footstep": -6, "step_run": -5, "tick": -8,
    "ui_blip": -10, "sizzle": -10, "riser": -6, "drip": -6, "swallow": -4, "gulp": -4,
}
DEFAULT_DB = -3

# Action -> cues relative to action start. "t" may be a number, "end", or negative (seconds before end).
# "every" repeats the cue from t until the end of the action.
ACTION_SFX = {
    "walk": [{"t": 0.25, "sfx": "footstep", "every": 0.5}],
    "run": [{"t": 0.15, "sfx": "step_run", "every": 0.33}],
    "jump": [{"t": 0.1, "sfx": "whoosh_fast"}, {"t": "end", "sfx": "jump_land"}],
    "fall": [{"t": 0.0, "sfx": "whoosh_slow"}, {"t": "end", "sfx": "fall_body"}],
    "hands_head": [{"t": 0.1, "sfx": "crowd_gasp", "gain": -6}, {"t": 0.0, "sfx": "swish_cloth"}],
    "wave": [{"t": 0.1, "sfx": "swish_cloth"}],
    "gesture": [{"t": 0.1, "sfx": "swish_cloth"}],
    "shrug": [{"t": 0.05, "sfx": "swish_cloth"}],
    "bend": [{"t": 0.0, "sfx": "swish_cloth"}],
    "hand_mouth": [{"t": 0.0, "sfx": "swish_cloth", "gain": -3}, {"t": 0.15, "sfx": "breath_in"}],
}


@functools.lru_cache(maxsize=None)
def _kit(sr: int) -> dict[str, list[np.ndarray]]:
    idx = foley.ensure()
    kit = {}
    for tag, files in idx["tags"].items():
        clips = []
        for f in files:
            x, fsr = sf.read(foley.FOLEY / f, dtype="float32")
            if fsr != sr:
                x = signal.resample_poly(x, sr, fsr).astype(np.float32)
            clips.append(x)
        kit[tag] = clips
    return kit


def _pitch(x: np.ndarray, ratio: float) -> np.ndarray:
    """Varispeed (pitch+time together, like tape): ratio>1 = higher/shorter."""
    if abs(ratio - 1) < 1e-4:
        return x
    pos = np.arange(0, len(x) - 1, ratio)
    return np.interp(pos, np.arange(len(x)), x).astype(np.float32)


def cue_track(cues: list[dict], total_s: float, sr: int = foley.SR, seed: int = 7) -> np.ndarray:
    kit = _kit(sr)
    rng = np.random.default_rng(seed)
    rr: dict[str, int] = {}
    out = np.zeros(int(total_s * sr) + 1, np.float32)
    for c in sorted(cues, key=lambda c: c["t"]):
        tag = c["sfx"]
        if tag not in kit:
            raise KeyError(f"unknown sfx tag {tag!r}; have {sorted(kit)}")
        vs = kit[tag]
        k = rr.get(tag, int(rng.integers(len(vs))))
        rr[tag] = k + 1
        clip = _pitch(vs[k % len(vs)], 1 + rng.uniform(-0.03, 0.03))
        db = LEVEL_DB.get(tag, DEFAULT_DB) + c.get("gain", 0.0) + rng.uniform(-1.5, 1.5)
        i = int(round(c["t"] * sr))
        if i < 0 or i >= len(out):
            continue
        n = min(len(clip), len(out) - i)
        out[i:i + n] += clip[:n] * 10 ** (db / 20)
    pk = np.max(np.abs(out)) if len(out) else 0
    if pk > 0.98:  # gentle safety limiter, only when stacked cues overshoot
        out = (np.tanh(out / pk * 1.5) / np.tanh(1.5) * 0.98).astype(np.float32)
    return out


def cues_for_perform(perform: list, start_s: float = 0.0) -> list[dict]:
    cues, t0 = [], start_s
    for step in perform:
        action, dur = step[0], float(step[1])
        for spec in ACTION_SFX.get(action, []):
            t = spec["t"]
            t = dur if t == "end" else (dur + t if t < 0 else t)
            times = np.arange(t, dur, spec["every"]) if spec.get("every") else [min(t, dur)]
            for tt in times:
                cue = {"t": round(t0 + float(tt), 4), "sfx": spec["sfx"]}
                if "gain" in spec:
                    cue["gain"] = spec["gain"]
                cues.append(cue)
        t0 += dur
    return cues


def _demo():
    kit = _kit(foley.SR)
    cues, t = [], 0.2
    for tag in foley.TAGS:
        cues.append({"t": t, "sfx": tag, "gain": -LEVEL_DB.get(tag, DEFAULT_DB)})  # demo at full level
        t += len(kit[tag][0]) / foley.SR + 0.3
    perf = cues_for_perform([["walk", 2.4, "neutral"], ["jump", 1.5, "shocked"], ["fall", 1.2, "sad"], ["hand_mouth", 1.0, "shocked"]], t + 0.5)
    cues += perf
    total = perf[-1]["t"] + 2.0
    y = cue_track(cues, total)
    out = foley.ROOT / "runs" / "foley_demo.wav"
    sf.write(out, y, foley.SR)
    assert np.isfinite(y).all() and np.max(np.abs(y)) <= 1.0
    print(f"wrote {out} ({total:.1f}s, peak {20 * np.log10(np.max(np.abs(y))):.1f} dBFS, {len(cues)} cues)")

    # per-tag checks on the source kit: peak, NaN, edge clicks, loudness, brightness, attack
    print(f"{'tag':14s} {'dur':>5s} {'rms':>6s} {'cent':>6s} {'atk ms':>6s} flags")
    weak = []
    for tag, vs in kit.items():
        for k, x in enumerate(vs):
            flags = []
            if not np.isfinite(x).all():
                flags.append("NaN")
            pk = np.max(np.abs(x))
            if abs(20 * np.log10(pk) + 3) > 0.3:
                flags.append(f"peak{20 * np.log10(pk):.1f}")
            if abs(x[0]) > 0.01 or abs(x[-1]) > 0.01:
                flags.append("edge-click")
            rms = 20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-12)
            if rms < -30:
                flags.append("quiet")
            X = np.abs(np.fft.rfft(x))
            f = np.fft.rfftfreq(len(x), 1 / foley.SR)
            cent = float(np.sum(f * X) / (np.sum(X) + 1e-9))
            atk = np.argmax(np.abs(x)) / foley.SR * 1000
            band = 10 * np.log10(np.sum(X[(f > 200) & (f < 4000)] ** 2) / (np.sum(X ** 2) + 1e-12) + 1e-12)
            if band < -14 and tag != "rumble_low":  # little energy where phone speakers play
                flags.append(f"phone-weak({band:.0f}dB)")
            if flags:
                weak.append((tag, k, flags))
            if k == 0:
                print(f"{tag:14s} {len(x) / foley.SR:5.2f} {rms:6.1f} {cent:6.0f} {atk:6.1f} {' '.join(flags)}")
    print("flagged:", sorted({(t, f[0]) for t, _, f in weak}) or "none")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--demo", action="store_true")
    a = ap.parse_args()
    if a.demo:
        _demo()
    else:
        print(json.dumps(ACTION_SFX, indent=1))
