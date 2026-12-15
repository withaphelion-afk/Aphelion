import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import { ThemeT } from "../schema";

/** Living background: drifting colour orbs + film grain. Never static = eyes stay on screen. */
export const Backdrop: React.FC<{ theme: ThemeT }> = ({ theme }) => {
  const f = useCurrentFrame(); const { fps } = useVideoConfig();
  const t = f / fps;
  const orb = (x: number, y: number, r: number, c: string, sp: number, ph: number) => (
    <div style={{ position: "absolute", width: r, height: r, borderRadius: "50%", background: `radial-gradient(circle, ${c}88 0%, ${c}33 35%, transparent 70%)`,
      left: x + Math.sin(t * sp + ph) * 160, top: y + Math.cos(t * sp * 0.8 + ph) * 220 }} />
  );
  return (
    <AbsoluteFill style={{ background: `linear-gradient(160deg, ${theme.bg} 0%, ${theme.bg2} 100%)`, overflow: "hidden" }}>
      {orb(-200, 100, 900, theme.accent, 0.35, 0)}
      {orb(500, 1100, 1000, theme.accent2, 0.28, 2)}
      {orb(300, 600, 600, theme.accent, 0.2, 4)}
      <AbsoluteFill style={{ background: "radial-gradient(ellipse at center, transparent 40%, rgba(0,0,0,.65) 100%)" }} />
      <svg width="100%" height="100%" style={{ position: "absolute", opacity: 0.07, mixBlendMode: "overlay" }}>
        <filter id="g"><feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves="2" seed={3} /></filter>
        <rect x={-(f * 37) % 200} y={-(f * 53) % 200} width="120%" height="120%" filter="url(#g)" />
      </svg>
    </AbsoluteFill>
  );
};
