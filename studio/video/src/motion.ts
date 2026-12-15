import { spring, interpolate, Easing, SpringConfig } from "remotion";

/** Central motion presets — every component uses these so all videos share one feel. */
export const SNAPPY = { damping: 12, stiffness: 180, mass: 0.5 };
export const SMOOTH = { damping: 200 };
export const POP = { damping: 9, stiffness: 220, mass: 0.6 };

export const enter = (frame: number, fps: number, delay = 0, config: Partial<SpringConfig> = SNAPPY) =>
  spring({ frame: frame - delay, fps, config });

export const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;
export const lerp = (f: number, a: [number, number], b: [number, number], ease = Easing.bezier(0.22, 1, 0.36, 1)) =>
  interpolate(f, a, b, { ...clamp, easing: ease });

/** Spread n reveals across the first `share` of a scene, so content keeps arriving while the voice talks. */
export const stagger = (i: number, n: number, d: number, share = 0.6) => Math.round((i * d * share) / Math.max(1, n));

/** Damped camera shake for impacts. */
export const shake = (frame: number, at: number, power = 14) => {
  const t = frame - at;
  if (t < 0 || t > 18) return { x: 0, y: 0 };
  const k = power * Math.exp(-t / 5);
  return { x: Math.sin(t * 2.7) * k, y: Math.cos(t * 3.3) * k * 0.6 };
};
