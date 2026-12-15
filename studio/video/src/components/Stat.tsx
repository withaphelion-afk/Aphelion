import { useCurrentFrame, useVideoConfig, AbsoluteFill } from "remotion";
import { enter, fadeOut } from "../motion";
export const Stat: React.FC<{ value: number; suffix: string; label: string; accent: string; total: number }> = (p) => {
  const f = useCurrentFrame(); const { fps } = useVideoConfig();
  const s = enter(f, fps);
  const n = Math.round(p.value * Math.min(1, enter(f, fps, 4) * 1.02));
  return (
    <AbsoluteFill style={{ justifyContent: "center", alignItems: "center", opacity: fadeOut(f, p.total) }}>
      <div style={{ fontSize: 220, fontWeight: 900, color: p.accent, transform: `scale(${0.8 + 0.2 * s})` }}>
        {n.toLocaleString()}{p.suffix}</div>
      <div style={{ fontSize: 60, opacity: s, marginTop: 20 }}>{p.label}</div>
    </AbsoluteFill>
  );
};
