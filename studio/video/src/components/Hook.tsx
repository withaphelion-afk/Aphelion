import { useCurrentFrame, useVideoConfig, AbsoluteFill } from "remotion";
import { enter, fadeOut } from "../motion";
export const Hook: React.FC<{ text: string; accent: string; total: number }> = ({ text, accent, total }) => {
  const f = useCurrentFrame(); const { fps } = useVideoConfig();
  const s = enter(f, fps);
  return (
    <AbsoluteFill style={{ justifyContent: "center", alignItems: "center", opacity: fadeOut(f, total) }}>
      <div style={{ fontSize: 110, fontWeight: 900, textAlign: "center", padding: 60, lineHeight: 1.05,
        transform: `scale(${0.6 + 0.4 * s}) translateY(${(1 - s) * 80}px)`, filter: `blur(${(1 - s) * 12}px)` }}>
        {text}
      </div>
      <div style={{ height: 14, width: `${s * 60}%`, background: accent, borderRadius: 7 }} />
    </AbsoluteFill>
  );
};
