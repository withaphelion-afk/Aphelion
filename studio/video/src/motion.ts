import { spring, interpolate } from "remotion";
// Central motion presets: every component uses these, so all videos feel consistent & smooth.
export const SPRING = { damping: 14, stiffness: 120, mass: 0.6 };
export const enter = (frame: number, fps: number, delay = 0) =>
  spring({ frame: frame - delay, fps, config: SPRING });
export const fadeOut = (frame: number, total: number, len = 12) =>
  interpolate(frame, [total - len, total], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
