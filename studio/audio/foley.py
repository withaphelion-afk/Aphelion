"""Procedural foley kit: every sound synthesized with numpy/scipy (offline, license-clean, deterministic).

ensure() writes assets/foley/<tag>_<n>.wav once (skips existing) + assets/foley/index.json.
Each generator takes a seeded numpy Generator and returns float32 mono at SR.
"""
from __future__ import annotations
import json, zlib
from pathlib import Path
import numpy as np
import soundfile as sf
from scipy import signal

try:
    from voice.voice import SR
except Exception:  # voice deps not importable here; keep in sync with voice/voice.py
    SR = 24_000

ROOT = Path(__file__).resolve().parent.parent
FOLEY = ROOT / "assets" / "foley"
VARIANTS = 4
PEAK = 10 ** (-3 / 20)  # -3 dBFS
NYQ = SR / 2


# ---------------------------------------------------------------- DSP helpers
def N(s):
    return max(1, int(s * SR))


def t_axis(s):
    return np.arange(N(s)) / SR


def noise(r, s, color="white"):
    x = r.standard_normal(N(s))
    if color == "pink":  # Voss-ish via 1/f spectral shaping
        X = np.fft.rfft(x)
        f = np.fft.rfftfreq(len(x), 1 / SR)
        f[0] = f[1]
        x = np.fft.irfft(X / np.sqrt(f), len(x))
    elif color == "brown":
        x = np.cumsum(x)
        x = signal.sosfilt(signal.butter(1, 15, "hp", fs=SR, output="sos"), x)
    return x / (np.max(np.abs(x)) + 1e-9)


def _f(f):
    return float(np.clip(f, 15, NYQ - 200))


def lp(x, f, order=2):
    return signal.sosfilt(signal.butter(order, _f(f), "lp", fs=SR, output="sos"), x)


def hp(x, f, order=2):
    return signal.sosfilt(signal.butter(order, _f(f), "hp", fs=SR, output="sos"), x)


def bp(x, lo, hi, order=2):
    lo, hi = _f(lo), _f(hi)
    if hi <= lo * 1.05:
        hi = min(lo * 1.3, NYQ - 200)
    return signal.sosfilt(signal.butter(order, [lo, hi], "bp", fs=SR, output="sos"), x)


def sweep_bp(x, centers, q=2.0, block=128):
    """Time-varying band-pass: center freq per sample (array), filter state carried across blocks."""
    out = np.zeros_like(x)
    zi = None
    for i in range(0, len(x), block):
        c = _f(centers[min(i + block // 2, len(centers) - 1)])
        bw = c / q
        sos = signal.butter(2, [_f(c - bw / 2), _f(c + bw / 2)], "bp", fs=SR, output="sos")
        if zi is None:
            zi = np.zeros((sos.shape[0], 2))
        out[i:i + block], zi = signal.sosfilt(sos, x[i:i + block], zi=zi)
    return out


def env_ad(s, a, d, curve=4.0):
    """Attack (linear, seconds) then exponential decay with time-constant-ish length d."""
    t = t_axis(s)
    e = np.where(t < a, t / max(a, 1e-4), np.exp(-curve * (t - a) / max(d, 1e-4)))
    return e


def bell(s, peak_at=0.5, sharp=2.0):
    """Asymmetric swell: rises to 1 at peak_at fraction then falls."""
    u = np.linspace(0, 1, N(s))
    p = np.clip(peak_at, 0.05, 0.95)
    e = np.where(u < p, (u / p) ** sharp, ((1 - u) / (1 - p)) ** sharp)
    return e


def tone(f0, f1, s, curve="exp"):
    """Sine with pitch glide f0->f1."""
    n = N(s)
    if curve == "exp":
        f = f0 * (f1 / f0) ** np.linspace(0, 1, n)
    else:
        f = np.linspace(f0, f1, n)
    return np.sin(2 * np.pi * np.cumsum(f) / SR)


def bubble(r, f=None, s=0.06, rise=None):
    """Minnaert bubble: damped sine with rising pitch (the 'plip' in water/gulps)."""
    f = f or r.uniform(500, 1500)
    rise = rise if rise is not None else r.uniform(1.4, 2.5)
    return tone(f, f * rise, s) * env_ad(s, 0.001, s, 5)


def modal(r, f0, ratios, s, decays, amps=None):
    t = t_axis(s)
    out = np.zeros_like(t)
    amps = amps or [1.0 / (i + 1) for i in range(len(ratios))]
    for k, d, a in zip(ratios, decays, amps):
        fk = f0 * k * r.uniform(0.99, 1.01)
        if fk < NYQ - 300:
            out += a * np.sin(2 * np.pi * fk * t + r.uniform(0, 6.28)) * np.exp(-t / d)
    return out


def add(dst, src, at_s, g=1.0):
    i = int(at_s * SR)
    if i >= len(dst):
        return dst
    n = min(len(src), len(dst) - i)
    dst[i:i + n] += src[:n] * g
    return dst


def room(x, r, size=0.25, wet=0.18, damp=3500):
    """Tiny synthetic room: exponentially-decaying filtered noise IR."""
    ir = noise(r, size) * np.exp(-6 * t_axis(size) / size)
    ir = lp(ir, damp)
    ir /= np.sqrt(np.sum(ir ** 2)) + 1e-9
    y = np.concatenate([x, np.zeros(len(ir))])
    w = signal.fftconvolve(y, ir)[:len(y)]
    return y + wet * w * (np.max(np.abs(y)) / (np.max(np.abs(w)) + 1e-9))


def grain_mod(r, s, rate=60, smooth=120):
    """Random crackly amplitude envelope (cloth/rustle/sizzle texture)."""
    g = np.abs(lp(r.standard_normal(N(s)), smooth))
    g = g ** r.uniform(1.5, 2.5)
    return g / (np.max(g) + 1e-9)


def phone(x, amt=0.6, lo=150, hi=1400):
    """Phone-speaker translation: saturate the low layer to add audible harmonics (the brain fills in the sub)."""
    x = np.asarray(x, np.float64)
    pk = np.max(np.abs(x)) + 1e-9
    h = bp(np.tanh(4 * x / pk), lo, hi)
    return x + amt * h * pk / (np.max(np.abs(h)) + 1e-9)


def finish(x, fade_in=0.002, fade_out=0.015):
    x = np.nan_to_num(np.asarray(x, np.float64))
    x = hp(x, 20, 1)  # kill DC
    n = len(x)
    fi, fo = min(N(fade_in), n // 4), min(N(fade_out), n // 3)
    if fi:
        x[:fi] *= np.linspace(0, 1, fi) ** 2
    if fo:
        x[-fo:] *= np.linspace(1, 0, fo) ** 2
    # trim trailing near-silence (keeps files tight), keep 10 ms
    thr = np.max(np.abs(x)) * 10 ** (-60 / 20)
    nz = np.nonzero(np.abs(x) > thr)[0]
    if len(nz):
        end = min(n, nz[-1] + N(0.01))
        x = x[:end]
        fo = min(N(0.005), len(x) // 3)
        if fo:
            x[-fo:] *= np.linspace(1, 0, fo)
    return (x / (np.max(np.abs(x)) + 1e-12) * PEAK).astype(np.float32)


# ---------------------------------------------------------------- generators
def impact_soft(r):
    s = r.uniform(0.25, 0.35)
    f = r.uniform(90, 130)
    body = tone(f, f * 0.6, s) * env_ad(s, 0.003, 0.12)
    tex = lp(noise(r, s), r.uniform(600, 1000)) * env_ad(s, 0.002, 0.05)
    return room(phone(body + 0.7 * tex), r, 0.2, 0.12, 2500)


def impact_hard(r):
    s = r.uniform(0.5, 0.7)
    f = r.uniform(55, 75)
    sub = tone(f * 1.6, f, s) * env_ad(s, 0.002, 0.35)
    mid = bp(noise(r, s), 200, 900) * env_ad(s, 0.001, 0.09)
    snap = bp(noise(r, s), 2000, 6000) * env_ad(s, 0.0005, 0.015)
    return room(phone(sub + 0.8 * mid) + 0.6 * snap, r, 0.35, 0.2)


def thud_body(r):
    s = r.uniform(0.35, 0.45)
    f = r.uniform(55, 85)
    body = tone(f * 1.4, f * 0.8, s) * env_ad(s, 0.004, 0.18)
    flesh = lp(noise(r, s), r.uniform(300, 500)) * env_ad(s, 0.003, 0.08)
    cloth = bp(noise(r, s), 1500, 5000) * env_ad(s, 0.002, 0.04) * 0.15
    return room(phone(body + flesh) + cloth, r, 0.2, 0.15, 2000)


def crack_bone(r):
    s = 0.35
    x = np.zeros(N(s))
    t0 = 0.0
    for _ in range(r.integers(4, 8)):
        cs = r.uniform(0.003, 0.009)
        c = bp(noise(r, cs + 0.02), r.uniform(1200, 2500), r.uniform(3500, 7000)) * env_ad(cs + 0.02, 0.0003, cs)
        add(x, c, t0, r.uniform(0.5, 1.0))
        t0 += r.uniform(0.004, 0.015)
    add(x, impact_soft(r) * 0.4, 0.0)
    snap = modal(r, r.uniform(700, 1100), [1, 2.7, 5.1], 0.12, [0.03, 0.015, 0.008])
    add(x, snap, 0.002, 0.35)
    return room(x, r, 0.15, 0.1)


def squish(r):
    s = r.uniform(0.3, 0.45)
    n = N(s)
    c = 300 + 700 * np.sin(np.linspace(0, np.pi, n)) ** 1.5 * r.uniform(0.7, 1.2)
    x = sweep_bp(noise(r, s, "pink"), c, q=3) * bell(s, r.uniform(0.25, 0.4), 1.2)
    x = x / (np.max(np.abs(x)) + 1e-9)
    for _ in range(r.integers(2, 5)):
        add(x, bubble(r, r.uniform(250, 600), 0.05, r.uniform(1.3, 1.8)), r.uniform(0.02, s * 0.7), 0.5)
    return x


def squelch(r):
    s = r.uniform(0.55, 0.75)
    n = N(s)
    wob = np.sin(2 * np.pi * r.uniform(18, 32) * t_axis(s)) * 0.5 + 0.5
    c = 250 + 900 * wob * np.linspace(1, 0.4, n)
    x = sweep_bp(noise(r, s, "pink"), c, q=4) * bell(s, 0.2, 1.0) * (0.5 + 0.5 * wob)
    x = x / (np.max(np.abs(x)) + 1e-9)
    for _ in range(r.integers(4, 8)):
        add(x, bubble(r, r.uniform(200, 500), 0.06, r.uniform(1.2, 2.0)), r.uniform(0, s * 0.8), r.uniform(0.3, 0.7))
    return x


def gulp(r):
    s = 0.28
    x = np.zeros(N(s))
    f = r.uniform(140, 220)
    add(x, tone(f, f * r.uniform(2.0, 2.8), 0.12) * env_ad(0.12, 0.004, 0.1, 3), 0.01)
    add(x, lp(noise(r, 0.15), 400) * env_ad(0.15, 0.01, 0.1), 0.0, 0.5)
    add(x, bubble(r, r.uniform(300, 450), 0.07, 1.6), 0.07, 0.6)
    return room(x, r, 0.12, 0.08, 1800)


def swallow(r):
    s = 0.65
    x = np.zeros(N(s))
    add(x, lp(noise(r, 0.35, "pink"), 700) * bell(0.35, 0.4), 0.0, 0.35)  # tongue/throat movement
    add(x, bp(noise(r, 0.02), 1500, 4000) * env_ad(0.02, 0.0005, 0.008), 0.18, 0.25)  # wet click
    add(x, gulp(r), 0.22, 1.0)
    return x


def pop(r):
    s = 0.12
    f = r.uniform(500, 900)
    x = tone(f, f * r.uniform(1.8, 2.6), s) * env_ad(s, 0.0008, 0.035, 5)
    x += bp(noise(r, s), 1500, 5000) * env_ad(s, 0.0003, 0.004) * 0.6
    return room(x, r, 0.1, 0.06)


def splash(r):
    s = r.uniform(0.9, 1.2)
    x = bp(noise(r, s), 400, 7000) * env_ad(s, 0.006, 0.35, 3)
    x += lp(noise(r, s), 300) * env_ad(s, 0.004, 0.12) * 0.8
    for _ in range(r.integers(25, 45)):  # droplets falling back
        at = r.exponential(0.18)
        if at < s - 0.08:
            add(x, bubble(r, r.uniform(900, 3000), 0.04), at, r.uniform(0.1, 0.4) * np.exp(-at * 2))
    return room(x, r, 0.25, 0.12)


def drip(r):
    s = 0.35
    x = np.zeros(N(s))
    f = r.uniform(700, 1200)
    add(x, tone(f, f * r.uniform(2.2, 3.2), 0.05) * env_ad(0.05, 0.0006, 0.035, 5), 0.0)
    add(x, bp(noise(r, 0.02), 2000, 6000) * env_ad(0.02, 0.0002, 0.003), 0.0, 0.3)
    return room(x, r, 0.3, 0.25, 4000)


def _whoosh(r, s, lo, hi, peak):
    n = N(s)
    u = np.linspace(0, 1, n)
    p = peak
    shape = np.where(u < p, (u / p) ** 1.5, ((1 - u) / (1 - p)) ** 1.2)
    c = lo + (hi - lo) * shape
    x = sweep_bp(noise(r, s, "pink"), c, q=1.6)
    x += 0.25 * sweep_bp(noise(r, s), c * 2.2, q=2.5)
    return x * shape ** 1.3


def whoosh_fast(r):
    return _whoosh(r, r.uniform(0.28, 0.38), r.uniform(300, 500), r.uniform(1800, 2800), r.uniform(0.45, 0.6))


def whoosh_slow(r):
    return _whoosh(r, r.uniform(0.8, 1.1), r.uniform(150, 250), r.uniform(900, 1500), r.uniform(0.5, 0.65))


def swish_cloth(r):
    s = r.uniform(0.2, 0.32)
    x = bp(noise(r, s), r.uniform(1200, 2000), r.uniform(5000, 8000)) * grain_mod(r, s, smooth=r.uniform(80, 160))
    x *= bell(s, r.uniform(0.3, 0.5), 1.0)
    x += 0.3 * bp(noise(r, s, "pink"), 300, 1200) * bell(s, 0.4, 1.5)
    return x


def _step(r, hard=1.0):
    s = 0.3
    x = np.zeros(N(s))
    f = r.uniform(60, 90)
    heel = tone(f * 1.3, f, 0.12) * env_ad(0.12, 0.002, 0.05 * hard) + lp(noise(r, 0.12), r.uniform(250, 450)) * env_ad(0.12, 0.001, 0.035)
    add(x, phone(heel, 0.8), 0.0, hard)
    grit = bp(noise(r, 0.06), r.uniform(900, 1500), r.uniform(3000, 5000)) * env_ad(0.06, 0.003, 0.03)
    add(x, grit, r.uniform(0.04, 0.08) / hard, 0.35)
    return room(x, r, 0.18, 0.15, 2500)


def footstep(r):
    return _step(r, 1.0)


def step_run(r):
    x = _step(r, 1.6)
    return add(x, swish_cloth(r) * 0.15, 0.0)


def jump_land(r):
    s = 0.6
    x = np.zeros(N(s))
    add(x, _step(r, 1.8), 0.0)
    add(x, _step(r, 1.8), r.uniform(0.012, 0.03), 0.9)
    add(x, thud_body(r), 0.0, 0.4)
    add(x, swish_cloth(r), 0.01, 0.25)
    return x


def fall_body(r):
    s = 1.3
    x = np.zeros(N(s))
    add(x, swish_cloth(r), 0.0, 0.35)
    add(x, thud_body(r), 0.08, 1.0)
    add(x, impact_soft(r), 0.1, 0.5)
    t = 0.1
    for g in (0.45, 0.25):  # limbs settling
        t += r.uniform(0.12, 0.25)
        add(x, thud_body(r), t, g)
    add(x, swish_cloth(r), t + 0.05, 0.2)
    return x


def heartbeat(r):
    s = 0.75
    x = np.zeros(N(s))
    for at, g in ((0.0, 1.0), (r.uniform(0.14, 0.2), 0.7)):  # lub-dub
        f = r.uniform(45, 60)
        b = tone(f * 1.5, f, 0.2) * env_ad(0.2, 0.012, 0.09, 4)
        b += 0.35 * tone(f * 3, f * 2, 0.2) * env_ad(0.2, 0.008, 0.05, 4)  # audible on phones
        add(x, phone(lp(b, 300), 0.7, 120, 600), at, g)
    return x


def _breath(r, s, lo, hi, rise, peak):
    n = N(s)
    c = np.linspace(lo, hi, n) if rise else np.linspace(hi, lo, n)
    x = sweep_bp(noise(r, s, "pink"), c, q=1.4)
    x += 0.5 * sweep_bp(noise(r, s), c * 2.6, q=3)  # second formant
    x += 0.15 * hp(noise(r, s), 4000)
    return x * bell(s, peak, 1.6)


def breath_in(r):
    return _breath(r, r.uniform(0.7, 1.0), r.uniform(500, 800), r.uniform(1300, 1900), True, r.uniform(0.55, 0.7))


def breath_out(r):
    return lp(_breath(r, r.uniform(0.8, 1.1), r.uniform(350, 500), r.uniform(900, 1300), False, r.uniform(0.2, 0.35)), 3000)


GLASS = [1.0, 2.32, 4.25, 6.63, 9.38]


def glass_tap(r):
    s = 0.9
    x = modal(r, r.uniform(1400, 2600), GLASS, s, [0.35, 0.22, 0.12, 0.07, 0.04], [1, 0.6, 0.4, 0.25, 0.15])
    x += bp(noise(r, s), 3000, 9000) * env_ad(s, 0.0002, 0.003) * 0.8
    return x


def glass_break(r):
    s = 1.6
    x = np.zeros(N(s))
    add(x, impact_hard(r), 0.0, 0.5)
    add(x, hp(noise(r, 0.3), 2500) * env_ad(0.3, 0.0005, 0.08), 0.0, 0.9)
    for _ in range(r.integers(40, 70)):  # shards
        at = r.exponential(0.22)
        if at < s - 0.3:
            sh = modal(r, r.uniform(2000, 7000), [1, 2.1, 3.7], 0.25, [0.08, 0.04, 0.02])
            add(x, sh, at, r.uniform(0.1, 0.45) * np.exp(-at * 1.5))
    return room(x, r, 0.4, 0.15, 6000)


def sizzle(r):
    s = r.uniform(1.5, 2.0)
    base = hp(noise(r, s), r.uniform(2500, 4000)) * (0.4 + 0.6 * grain_mod(r, s, smooth=40))
    crackle = np.zeros(N(s))
    idx = r.integers(0, N(s), r.integers(80, 160))
    crackle[idx] = r.uniform(-1, 1, len(idx))
    crackle = bp(crackle, 1500, 8000)
    x = base * 0.5 + crackle * 3
    return x * bell(s, 0.15, 0.4)


def rumble_low(r):
    s = r.uniform(2.5, 3.2)
    t = t_axis(s)
    x = lp(noise(r, s, "brown"), 90, 4)
    x += 0.6 * np.sin(2 * np.pi * r.uniform(32, 45) * t) * (0.6 + 0.4 * np.sin(2 * np.pi * r.uniform(0.3, 0.8) * t))
    x += 0.15 * lp(noise(r, s), 250) * (0.5 + 0.5 * grain_mod(r, s, smooth=8))  # gravelly harmonics, audible on phones
    return phone(x, 0.5, 100, 500) * bell(s, 0.35, 0.8)


def riser(r):
    s = r.uniform(1.8, 2.4)
    n = N(s)
    c = 300 * (r.uniform(18, 24)) ** np.linspace(0, 1, n)
    x = sweep_bp(noise(r, s), c, q=2.5)
    x = x / (np.max(np.abs(x)) + 1e-9)
    x += 0.35 * tone(r.uniform(110, 160), r.uniform(700, 900), s) * np.linspace(0, 1, n) ** 2
    e = np.linspace(0, 1, n) ** 2.5
    e[-N(0.04):] *= np.linspace(1, 0, N(0.04))
    return x * e


def hit_stinger(r):
    s = 1.8
    x = np.zeros(N(s))
    add(x, phone(tone(130, 38, s) * env_ad(s, 0.002, 0.8, 4), 0.7), 0.0, 1.0)
    add(x, bp(noise(r, 0.4), 150, 4000) * env_ad(0.4, 0.001, 0.12), 0.0, 0.7)
    root = r.choice([110.0, 98.0, 123.47])
    chord = sum(np.sin(2 * np.pi * root * m * t_axis(s) * (1 + r.uniform(-0.003, 0.003))) for m in (1, 1.5, 2, 3))
    add(x, lp(chord, 2000) * env_ad(s, 0.004, 1.2, 3), 0.0, 0.18)
    return room(x, r, 1.0, 0.3, 3000)


def tick(r):
    s = 0.06
    x = bp(noise(r, s), r.uniform(2500, 3500), r.uniform(5500, 7000)) * env_ad(s, 0.0002, 0.003)
    x += modal(r, r.uniform(1800, 2600), [1, 2.76], s, [0.012, 0.006]) * 0.5
    return x


def ui_blip(r):
    notes = [(880, 1320), (660, 990), (784, 1175), (1046, 1568)][r.integers(0, 4)]
    s = 0.22
    x = np.zeros(N(s))
    for i, f in enumerate(notes):
        d = 0.09
        tt = t_axis(d)
        nt = (np.sin(2 * np.pi * f * tt) + 0.2 * np.sin(4 * np.pi * f * tt)) * env_ad(d, 0.004, 0.08, 3)
        add(x, nt, i * 0.075)
    return x


def crowd_gasp(r):
    s = 1.1
    x = np.zeros(N(s))
    for _ in range(r.integers(9, 16)):
        d = r.uniform(0.35, 0.6)
        lo = r.uniform(400, 1100)
        v = _breath(r, d, lo, lo * r.uniform(1.6, 2.4), True, r.uniform(0.25, 0.45))
        v = v / (np.max(np.abs(v)) + 1e-9)
        add(x, v, r.uniform(0, 0.18), r.uniform(0.4, 1.0))
    return room(x, r, 0.5, 0.25, 4000)


def wind_ambience(r):
    s = 4.0
    n = N(s)
    t = t_axis(s)
    c = 400 + 300 * np.sin(2 * np.pi * r.uniform(0.08, 0.2) * t + r.uniform(0, 6)) + 120 * lp(r.standard_normal(n), 1.5) / 0.05
    c = np.clip(c, 180, 1200)
    x = sweep_bp(noise(r, s, "pink"), c, q=3)
    x += 0.5 * lp(noise(r, s, "brown"), 200)
    gust = 0.6 + 0.4 * np.sin(2 * np.pi * r.uniform(0.1, 0.25) * t + r.uniform(0, 6))
    fade = np.minimum(1, np.minimum(t / 0.5, (s - t) / 0.5))
    return x * gust * fade


def room_tone(r):
    s = 4.0
    t = t_axis(s)
    x = lp(noise(r, s, "brown"), 600) + 0.6 * bp(noise(r, s, "pink"), 150, 2500)
    fade = np.minimum(1, np.minimum(t / 0.3, (s - t) / 0.3))
    return x * fade


GENERATORS = {g.__name__: g for g in (
    impact_soft, impact_hard, thud_body, crack_bone, squish, squelch, gulp, swallow, pop, splash, drip,
    whoosh_fast, whoosh_slow, swish_cloth, footstep, step_run, jump_land, fall_body, heartbeat,
    breath_in, breath_out, glass_tap, glass_break, sizzle, rumble_low, riser, hit_stinger, tick,
    ui_blip, crowd_gasp, wind_ambience, room_tone)}
TAGS = list(GENERATORS)


def render(tag: str, n: int) -> np.ndarray:
    r = np.random.default_rng(zlib.crc32(f"{tag}:{n}".encode()))
    return finish(GENERATORS[tag](r))


def ensure(dir: Path | str = FOLEY, variants: int = VARIANTS) -> dict:
    d = Path(dir)
    d.mkdir(parents=True, exist_ok=True)
    idx = {"sr": SR, "tags": {}, "durations": {}}
    for tag in TAGS:
        files, durs = [], []
        for n in range(variants):
            p = d / f"{tag}_{n}.wav"
            if not p.exists():
                sf.write(p, render(tag, n), SR, subtype="PCM_16")
            files.append(p.name)
            durs.append(round(sf.info(p).duration, 4))
        idx["tags"][tag], idx["durations"][tag] = files, durs
    (d / "index.json").write_text(json.dumps(idx, indent=1))
    return idx


if __name__ == "__main__":
    i = ensure()
    print(f"{len(i['tags'])} tags x {VARIANTS} variants -> {FOLEY}")
